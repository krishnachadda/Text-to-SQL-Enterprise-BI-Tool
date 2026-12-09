import sqlparse
from sqlparse.sql import Statement
from typing import Tuple

FORBIDDEN_KEYWORDS = {
    "DROP", "DELETE", "INSERT", "UPDATE", "ALTER", 
    "TRUNCATE", "GRANT", "REVOKE", "EXEC", "EXECUTE"
}

def validate_sql(sql: str) -> Tuple[bool, str]:
    """
    Validates that the SQL query is safe and read-only.
    Returns (is_valid, error_message).
    """
    if not sql or not sql.strip():
        return False, "SQL query is empty."

    # Parse query into tokens
    parsed = sqlparse.parse(sql)
    if not parsed:
        return False, "Could not parse SQL query."

    # Check for multiple statements (prevent SQL injection chaining)
    if len(parsed) > 1:
        # Check if there are non-empty subsequent statements
        non_empty = [s for s in parsed if s.to_unicode().strip().strip(';')]
        if len(non_empty) > 1:
            return False, "Multiple SQL statements are not permitted."

    stmt: Statement = parsed[0]
    first_token = stmt.get_type()

    # Allow only SELECT statements (or CTEs starting with WITH)
    if first_token not in ("SELECT", "UNKNOWN"):
        return False, f"Unauthorized query type: {first_token}. Only SELECT queries are permitted."

    # Token-level inspection for destructive keywords
    for token in stmt.flatten():
        val = token.value.upper()
        if val in FORBIDDEN_KEYWORDS:
            return False, f"Forbidden SQL keyword detected: {val}"

    return True, ""

if __name__ == "__main__":
    test_safe = "SELECT customer_id, company_name FROM customers LIMIT 10;"
    test_unsafe = "DELETE FROM customers WHERE customer_id = 'ALFKI';"
    
    print("Safe query check:", validate_sql(test_safe))
    print("Unsafe query check:", validate_sql(test_unsafe))