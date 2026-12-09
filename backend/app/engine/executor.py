from sqlalchemy import create_engine, text
import pandas as pd
from typing import Dict, Any, Tuple
from backend.app.engine.validator import validate_sql

DB_URI = "postgresql+psycopg2://admin:adminpassword@127.0.0.1:5433/business_db"
engine = create_engine(DB_URI)

def execute_sql(sql: str) -> Tuple[bool, Any, str]:
    """
    Validates and executes SQL query against PostgreSQL.
    Returns (success_flag, data_records_or_none, error_message).
    """
    # 1. Validation check (Phase 6)
    is_valid, validation_err = validate_sql(sql)
    if not is_valid:
        return False, None, f"Validation Error: {validation_err}"

    # 2. Execution (Phase 7)
    try:
        with engine.connect() as connection:
            # Set statement timeout to 10 seconds to prevent runaway queries
            connection.execute(text("SET statement_timeout = 10000;"))
            
            # Load results into a Pandas DataFrame
            df = pd.read_sql_query(text(sql), connection)
            
            # Convert NaN / Null values to None for valid JSON serialization
            records = df.to_dict(orient="records")
            return True, records, ""
            
    except Exception as db_err:
        return False, None, f"Database Execution Error: {str(db_err)}"

if __name__ == "__main__":
    sample_query = """
    SELECT c.customer_id, c.company_name, COUNT(o.order_id) AS order_count
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_id, c.company_name
    ORDER BY order_count DESC
    LIMIT 5;
    """
    success, data, err = execute_sql(sample_query)
    print("Execution Success:", success)
    print("Returned Records:", data)
    if err:
        print("Error:", err)