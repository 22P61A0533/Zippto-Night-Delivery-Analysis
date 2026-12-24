
import pandas as pd
import json
from pathlib import Path

# ==================================================
# 0. PROJECT PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "DataFiles"
OTHER_DIR = PROJECT_DIR / "Other"

# ==================================================
# 1. FILES TO INSPECT
# ==================================================

files = [
    "cost_rider_by_hour.csv",
    "customers.csv",
    "experiment_assignment.csv",
    "orders.csv",
    "riders.csv",
    "stores.csv"
]

# Store inspection results
report = []

for filename in files:

    filepath = DATA_DIR / filename

    print("\n" + "=" * 60)
    print("FILE:", filename)
    print("=" * 60)

    # Read CSV file
    df = pd.read_csv(filepath)

    # Basic information
    print("Total rows:", len(df))
    print("Total columns:", len(df.columns))

    print("\nColumn names:")
    print(list(df.columns))

    print("\nData types:")
    print(df.dtypes.to_string())

    print("\nFirst 5 rows:")
    print(df.head().to_string(index=False))

    print("\nMissing values:")
    print(df.isnull().sum().to_string())

    # Save results
    report.append(f"\n{'=' * 60}\nFILE: {filename}\n")
    report.append(f"Rows: {len(df)}\n")
    report.append(f"Columns: {len(df.columns)}\n")
    report.append(f"Column names: {list(df.columns)}\n")
    report.append(f"\nData types:\n{df.dtypes.to_string()}\n")
    report.append(f"\nFirst 5 rows:\n{df.head().to_string(index=False)}\n")
    report.append(f"\nMissing values:\n{df.isnull().sum().to_string()}\n")

# ==================================================
# 2. INSPECT JSON FILE
# ==================================================

json_path = DATA_DIR / "cost_sheet.json"

with open(json_path, "r", encoding="utf-8") as file:
    cost_data = json.load(file)

print("\nCOST SHEET JSON:")
print(json.dumps(cost_data, indent=4))

report.append("\nCOST SHEET JSON:\n")
report.append(json.dumps(cost_data, indent=4))

# ==================================================
# 3. INSPECT DOCUMENTATION
# ==================================================

documentation_files = {
    "README.md": PROJECT_DIR / "README.md",
    "questions.md": PROJECT_DIR / "questions.md"
}

for filename, filepath in documentation_files.items():

    with open(filepath, "r", encoding="utf-8") as file:
        content = file.read()

    print(f"\n{filename}:")
    print(content)

    report.append(f"\n{filename}:\n{content}\n")

# ==================================================
# 4. SAVE INSPECTION REPORT
# ==================================================

output_path = OTHER_DIR / "inspection_report.txt"

with open(output_path, "w", encoding="utf-8") as file:
    file.write("\n".join(report))

print("\nInspection completed!")
print("Report saved at:", output_path)
