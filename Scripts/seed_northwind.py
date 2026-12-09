import urllib.request
import psycopg2

SQL_URL = "https://raw.githubusercontent.com/pthom/northwind_psql/master/northwind.sql"

def seed_database():
    print("1. Downloading Northwind SQL dump...")
    response = urllib.request.urlopen(SQL_URL)
    sql_script = response.read().decode('utf-8')

    print("2. Connecting to PostgreSQL container on port 5433...")
    try:
        conn = psycopg2.connect(
            dbname="business_db",
            user="admin",
            password="adminpassword",
            host="127.0.0.1",
            port="5433"  # <-- Connect to 5433
        )
        conn.autocommit = True
        cur = conn.cursor()

        print("3. Executing SQL script into business_db...")
        cur.execute(sql_script)
        print("✅ Success: Northwind database is populated!")

    except Exception as e:
        print(f"❌ Error seeding database: {e}")
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    seed_database()