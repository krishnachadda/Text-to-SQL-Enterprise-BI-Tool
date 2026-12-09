from sqlalchemy import create_engine, inspect
from typing import List, Optional

# Database connection string pointing to our Docker container
DB_URI = "postgresql+psycopg2://admin:adminpassword@127.0.0.1:5433/business_db"

def extract_schema_representation(table_names: Optional[List[str]] = None) -> str:
    """
    Connects to the PostgreSQL database, inspects the tables, 
    and returns a token-optimized string for the LLM.
    """
    engine = create_engine(DB_URI)
    inspector = inspect(engine)
    
    schema_text = []
    # Ignore tables that don't hold business data (like PostGIS or migration tracking)
    ignore_tables = ['alembic_version', 'spatial_ref_sys']
    
    tables = inspector.get_table_names()
    if table_names is not None:
        missing_tables = set(table_names) - set(tables)
        if missing_tables:
            raise ValueError(f"Unknown table(s): {', '.join(sorted(missing_tables))}")
        tables = table_names
    
    for table in tables:
        if table in ignore_tables:
            continue
            
        # 1. Table Name
        table_def = f"Table: {table}\nColumns:\n"
        
        # 2. Columns and Data Types
        for col in inspector.get_columns(table):
            table_def += f" - {col['name']} ({col['type']})\n"
            
        # 3. Primary Keys
        pk = inspector.get_pk_constraint(table)
        if pk and pk.get('constrained_columns'):
            table_def += f"Primary Key: {', '.join(pk['constrained_columns'])}\n"
            
        # 4. Explicit Foreign Keys (Crucial for smaller LLMs to map JOINs correctly)
        fks = inspector.get_foreign_keys(table)
        if fks:
            table_def += "Foreign Keys:\n"
            for fk in fks:
                constrained = ", ".join(fk['constrained_columns'])
                referred = ", ".join(fk['referred_columns'])
                table_def += f" - {constrained} -> {fk['referred_table']}({referred})\n"
                
        schema_text.append(table_def)
        
    # Separate each table block with a clear delimiter
    return "\n---\n".join(schema_text)

if __name__ == "__main__":
    print("Extracting LLM-optimized schema...\n")
    optimized_schema = extract_schema_representation()
    print(optimized_schema)