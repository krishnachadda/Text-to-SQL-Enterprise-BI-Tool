import io
import re

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi import File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import inspect
from typing import List, Dict, Any, Optional

from backend.app.engine.executor import engine
from backend.app.engine.repair_loop import execute_with_retry
from backend.app.engine.schema_extractor import extract_schema_representation
from backend.app.engine.sql_generator import llm  # <-- Import the LLM to generate the answer

MAX_CSV_SIZE = 10 * 1024 * 1024

app = FastAPI(
    title="Text-to-SQL Enterprise BI API",
    version="1.0.0",
    description="Local Enterprise BI Pipeline with Ollama & PostgreSQL"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"], 
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    question: str
    table_name: Optional[str] = None

class QueryResponse(BaseModel):
    question: str
    generated_sql: str
    success: bool
    attempts: int
    data: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    answer: Optional[str] = None  # <-- NEW FIELD FOR THE HUMAN ANSWER


def normalize_identifier(value: str, fallback: str) -> str:
    identifier = re.sub(r"[^a-zA-Z0-9_]+", "_", value).strip("_").lower()
    if not identifier:
        identifier = fallback
    if identifier[0].isdigit():
        identifier = f"{fallback}_{identifier}"
    return identifier[:63]


def normalize_column_names(columns: List[Any]) -> List[str]:
    normalized = []
    used = set()

    for index, column in enumerate(columns, start=1):
        base_name = normalize_identifier(str(column), f"column_{index}")
        name = base_name
        suffix = 2
        while name in used:
            ending = f"_{suffix}"
            name = f"{base_name[:63 - len(ending)]}{ending}"
            suffix += 1
        normalized.append(name)
        used.add(name)

    return normalized

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/schema")
def get_schema():
    return {"schema": extract_schema_representation()}


@app.get("/tables")
def get_tables():
    ignored_tables = {"alembic_version", "spatial_ref_sys"}
    return {"tables": [table for table in inspect(engine).get_table_names() if table not in ignored_tables]}


@app.post("/upload-csv")
def upload_csv(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please choose a CSV file.")

    contents = file.file.read(MAX_CSV_SIZE + 1)
    if len(contents) > MAX_CSV_SIZE:
        raise HTTPException(status_code=413, detail="CSV files must be 10 MiB or smaller.")

    try:
        data = pd.read_csv(io.BytesIO(contents))
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="The selected file is not a valid CSV.") from exc

    if data.empty or len(data.columns) == 0:
        raise HTTPException(status_code=400, detail="The CSV must include column headers and at least one data row.")

    raw_table_name = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1].rsplit(".", 1)[0]
    table_name = normalize_identifier(raw_table_name, "dataset")
    data.columns = normalize_column_names(list(data.columns))

    if inspect(engine).has_table(table_name):
        raise HTTPException(
            status_code=409,
            detail=f"A table named '{table_name}' already exists. Rename the CSV file to use a different table name.",
        )

    data.to_sql(table_name, con=engine, if_exists="fail", index=False)
    return {
        "table_name": table_name,
        "rows": len(data),
        "columns": list(data.columns),
    }

@app.post("/generate-sql", response_model=QueryResponse)
def handle_generate_sql(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    if request.table_name and not inspect(engine).has_table(request.table_name):
        raise HTTPException(status_code=404, detail="The selected dataset table does not exist.")
    
    try:
        result = execute_with_retry(request.question, table_name=request.table_name)
        
        # --- NEW: GENERATE NATURAL LANGUAGE ANSWER ---
        ai_answer = "No data returned."
        if result["success"] and result["data"]:
            # Give the LLM the user's question and the top 5 rows of data
            prompt = f"Question: {request.question}\nData: {result['data'][:5]}\nProvide a direct, conversational 1-sentence answer to the question using the data provided. Do not explain the SQL."
            ai_response = llm.invoke(prompt)
            ai_answer = ai_response.content.strip()
        # ---------------------------------------------

        return QueryResponse(
            question=request.question,
            generated_sql=result["final_sql"],
            success=result["success"],
            attempts=result["attempts"],
            data=result["data"],
            error=result.get("error"),
            answer=ai_answer  # <-- SEND IT TO THE FRONTEND
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))