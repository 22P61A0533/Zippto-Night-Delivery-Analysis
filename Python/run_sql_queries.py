
import sqlite3
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. PROJECT SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

DATA_DIR = PROJECT_DIR / "DataFiles"
SQL_DIR = PROJECT_DIR / "SQL"
OTHER_DIR = PROJECT_DIR / "Other"

DATABASE_PATH = OTHER_DIR / "zippto_analysis.db"
SQL_FILE = SQL_DIR / "business_questions_queries.sql"

print("Starting Zippto SQL analysis...")

# --------------------------------------------------
# 2. LOAD CSV FILES
# --------------------------------------------------

csv_files = {
    "raw_orders": "orders.csv",
    "clean_delivered_orders": "clean_delivered_orders.csv",
    "clean_refunds": "clean_refunds.csv",
    "experiment_assignment": "experiment_assignment.csv",
    "night_vs_day_profitability": "night_vs_day_profitability.csv",
    "unit_economics_by_city_hour": "unit_economics_by_city_hour.csv"
}

# --------------------------------------------------
# 3. CONNECT TO SQLITE DATABASE
# --------------------------------------------------

connection = sqlite3.connect(DATABASE_PATH)

print("\nConnected to SQLite database.")

# --------------------------------------------------
# 4. IMPORT CSV FILES AS DATABASE TABLES
# --------------------------------------------------

for table_name, file_name in csv_files.items():

    file_path = DATA_DIR / file_name

    if not file_path.exists():
        print(f"WARNING: {file_name} not found. Skipping.")
        continue

    print(f"\nImporting {file_name}...")

    df = pd.read_csv(file_path)

    # Convert timestamps to IST wall-clock values.
    # Removing timezone information here prevents SQLite
    # from converting IST hours into UTC during strftime.

    if "created_at_ist" in df.columns:

        timestamps = pd.to_datetime(
            df["created_at_ist"],
            utc=True,
            errors="coerce"
        )

        df["created_at_ist"] = (
            timestamps
            .dt.tz_convert("Asia/Kolkata")
            .dt.tz_localize(None)
            .dt.strftime("%Y-%m-%d %H:%M:%S")
        )

    df.to_sql(
        table_name,
        connection,
        if_exists="replace",
        index=False
    )

    print(f"Imported {len(df):,} rows into {table_name}.")

# --------------------------------------------------
# 5. CHECK DATABASE TABLES
# --------------------------------------------------

print("\nChecking database tables...")

tables = pd.read_sql_query(
    """
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name;
    """,
    connection
)

print(tables.to_string(index=False))

# --------------------------------------------------
# 6. READ SQL FILE
# --------------------------------------------------

if not SQL_FILE.exists():

    print("\nERROR: business_questions_queries.sql not found.")
    connection.close()
    raise FileNotFoundError(SQL_FILE)

with open(SQL_FILE, "r", encoding="utf-8") as file:
    sql_content = file.read()

# --------------------------------------------------
# 7. SPLIT AND EXECUTE SQL QUERIES
# --------------------------------------------------

print("\nExecuting SQL queries...")

statements = []
current_statement = ""

for line in sql_content.splitlines():

    stripped_line = line.strip()

    # Ignore empty lines and SQL comments.
    if not stripped_line or stripped_line.startswith("--"):
        continue

    current_statement += line + "\n"

    if sqlite3.complete_statement(current_statement):
        statement = current_statement.strip()

        if statement:
            statements.append(statement)

        current_statement = ""

if current_statement.strip():
    print("WARNING: An incomplete SQL statement was found.")

# --------------------------------------------------
# 8. DISPLAY QUERY RESULTS
# --------------------------------------------------

successful_queries = 0
failed_queries = 0

for query_number, query in enumerate(statements, start=1):

    print("\n" + "=" * 65)
    print(f"QUERY {query_number}")
    print("=" * 65)

    try:

        result = pd.read_sql_query(query, connection)

        if result.empty:
            print("Query executed successfully. No rows returned.")

        else:
            print(result.to_string(index=False))

        successful_queries += 1

    except Exception as error:

        print("QUERY FAILED:")
        print(error)

        failed_queries += 1

# --------------------------------------------------
# 9. FINAL SUMMARY
# --------------------------------------------------

print("\n" + "=" * 65)
print("SQL EXECUTION SUMMARY")
print("=" * 65)

print(f"Total queries: {len(statements)}")
print(f"Successful queries: {successful_queries}")
print(f"Failed queries: {failed_queries}")

print(f"\nDatabase saved at: {DATABASE_PATH}")

connection.close()

print("\nSQL analysis completed.")
