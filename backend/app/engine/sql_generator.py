import re
from typing import Optional
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from backend.app.engine.schema_extractor import extract_schema_representation


llm = ChatOllama(
    model="qwen2.5-coder:3b",  # <-- UPDATE THIS LINE
    temperature=0.0,
    base_url="http://127.0.0.1:11434"
)

# --- PHASE 10: THE SEMANTIC LAYER ---
SEMANTIC_RULES = """
### Business Rules & Definitions:
1. "Top customers": Always rank by the total number of orders (COUNT(o.order_id)) in DESCENDING order. Join the customers and orders tables.
2. "Revenue" or "Sales": Always calculate using SUM(unit_price * quantity * (1 - discount)) from the order_details table.
3. Limits: If the user explicitly asks for a specific number (e.g., "Top 5", "Show me 10"), use that EXACT number in your LIMIT clause. Only default to LIMIT 50 if no number is specified.
4. "Categories": The products table only contains category_id. If a user asks about categories, you MUST JOIN the categories table to the products table and use categories.category_name.
"""

# Enterprise SQL Prompt Template
PROMPT_TEMPLATE = """You are an expert PostgreSQL developer for an Enterprise BI tool.
Given an input question, the database schema, and our specific business rules, generate a syntactically correct PostgreSQL query.

### Database Schema:
{schema}

{semantic_rules}

### Instructions:
1. Output ONLY the raw SQL query.
2. Do NOT wrap the query in markdown backticks (```sql or ```).
3. Do NOT include any explanations, reasoning, comments, or extra text.
4. Always qualify column names or use clear table aliases when joining tables.

Question: {question}
SQL Query:"""

prompt = PromptTemplate(
    input_variables=["schema", "semantic_rules", "question"],
    template=PROMPT_TEMPLATE
)

# Define chain
sql_chain = prompt | llm

def clean_sql_output(raw_sql: str) -> str:
    """Removes markdown code fences and extraneous whitespace."""
    cleaned = re.sub(r"```sql\s*", "", raw_sql, flags=re.IGNORECASE)
    cleaned = re.sub(r"```\s*", "", cleaned)
    return cleaned.strip()

def generate_sql(question: str, table_name: Optional[str] = None) -> str:
    """Extracts schema, injects semantic rules, calls Ollama, and returns clean PostgreSQL query."""
    schema = extract_schema_representation([table_name] if table_name else None)
    semantic_rules = SEMANTIC_RULES
    if table_name:
        semantic_rules = (
            f"### Dataset Scope:\n"
            f"Use only the `{table_name}` table shown in the schema. Do not query or join any other table.\n"
            "Treat the selected table's columns as the source of truth; do not apply assumptions from other datasets."
        )
    
    response = sql_chain.invoke({
        "schema": schema, 
        "semantic_rules": semantic_rules,
        "question": question
    })
    return clean_sql_output(response.content)

if __name__ == "__main__":
    test_question = "List the top 5 customers."
    print("Generating SQL with Semantic Layer...")
    print(generate_sql(test_question))