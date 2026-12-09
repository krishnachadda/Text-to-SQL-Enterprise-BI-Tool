from backend.app.engine.sql_generator import generate_sql, llm, clean_sql_output
from backend.app.engine.executor import execute_sql
from backend.app.engine.schema_extractor import extract_schema_representation
from langchain_core.prompts import PromptTemplate
import logging

# Set up logging to watch the agent think in the terminal
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# The specialized prompt for error recovery
REPAIR_PROMPT = """You are an expert PostgreSQL developer. 
Your previous SQL query failed to execute due to a database error.

### Database Schema:
{schema}

### Dataset Scope:
{table_scope}

### Original Question:
{question}

### Failed SQL Query:
{failed_sql}

### Database Error Message:
{error_message}

### Instructions:
1. Analyze the database error message and the failed SQL.
2. Fix the syntax or logic error causing the issue.
3. Output ONLY the corrected raw SQL query.
4. Do NOT wrap the query in markdown backticks.
5. Do NOT include any explanations or apologies.

Corrected SQL Query:"""

repair_prompt_template = PromptTemplate(
    input_variables=["schema", "table_scope", "question", "failed_sql", "error_message"],
    template=REPAIR_PROMPT
)

repair_chain = repair_prompt_template | llm

def execute_with_retry(question: str, max_retries: int = 3, table_name: str | None = None) -> dict:
    """
    Attempts to generate and execute SQL. If it fails, it loops back to the LLM
    with the error message to self-correct up to `max_retries` times.
    """
    logger.info(f"Generating initial SQL for: '{question}'")
    current_sql = generate_sql(question, table_name=table_name)
    schema = extract_schema_representation([table_name] if table_name else None)
    table_scope = (
        f"Only query the `{table_name}` table. Do not query or join other tables."
        if table_name
        else "Use the available database schema as needed."
    )
    
    for attempt in range(1, max_retries + 1):
        logger.info(f"--- Execution Attempt {attempt} ---")
        logger.info(f"Executing Query:\n{current_sql}")
        
        success, data, error_msg = execute_sql(current_sql)
        
        if success:
            logger.info("✅ Execution successful!")
            return {
                "success": True,
                "attempts": attempt,
                "final_sql": current_sql,
                "data": data
            }
            
        logger.warning(f"❌ Execution failed: {error_msg}")
        
        if attempt == max_retries:
            logger.error("Max retries reached. Failing gracefully.")
            break
            
        logger.info("Initiating Agentic Self-Repair...")
        # Send the context and the error back to the LLM
        response = repair_chain.invoke({
            "schema": schema,
            "table_scope": table_scope,
            "question": question,
            "failed_sql": current_sql,
            "error_message": error_msg
        })
        current_sql = clean_sql_output(response.content)

    return {
        "success": False,
        "attempts": max_retries,
        "final_sql": current_sql,
        "error": error_msg,
        "data": None
    }

if __name__ == "__main__":
    # We ask a slightly ambiguous question to intentionally trip up the LLM
    # and force it to use the repair loop.
    tricky_question = "What is the total revenue of all discontinued products grouped by their supplier's city?"
    result = execute_with_retry(tricky_question)
    
    print("\n=== FINAL AGENT RESULT ===")
    print(f"Success: {result['success']}")
    print(f"Attempts Needed: {result['attempts']}")
    if result['success']:
        print(f"Data Sample: {result['data'][:2]}")