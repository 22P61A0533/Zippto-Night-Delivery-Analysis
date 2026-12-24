
import pandas as pd
from pathlib import Path

# ==================================================
# 0. PROJECT PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "DataFiles"

# ==================================================
# 1. LOAD EXPERIMENT DATA
# ==================================================

print("Loading experiment data...")

assignments = pd.read_csv(
    DATA_DIR / "experiment_assignment.csv"
)

customers = pd.read_csv(
    DATA_DIR / "customers.csv"
)

# ==================================================
# 2. EXPERIMENT GROUP COUNTS
# ==================================================

print("\n1. Experiment group counts")

print(
    assignments["experiment_group"]
    .value_counts()
)

# ==================================================
# 3. EXPERIMENT GROUP PERCENTAGES
# ==================================================

print("\n2. Experiment group percentages")

print(
    assignments["experiment_group"]
    .value_counts(normalize=True) * 100
)

# ==================================================
# 4. CHECK DUPLICATE CUSTOMER ASSIGNMENTS
# ==================================================

print("\n3. Checking duplicate customer assignments")

print(
    "Duplicate customer IDs:",
    assignments["customer_id"].duplicated().sum()
)

# ==================================================
# 5. CHECK MISSING VALUES
# ==================================================

print("\n4. Checking missing values")

print(assignments.isnull().sum())

# ==================================================
# 6. CHECK CITY DISTRIBUTION
# ==================================================

print("\n5. Checking city distribution")

assignment_customers = assignments.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

print(
    pd.crosstab(
        assignment_customers["city"],
        assignment_customers["experiment_group"]
    )
)

# ==================================================
# 7. CHECK ASSIGNMENT DATES
# ==================================================

print("\n6. Checking assignment dates")

assignments["assigned_at"] = pd.to_datetime(
    assignments["assigned_at"],
    errors="coerce"
)

print("Earliest assignment:", assignments["assigned_at"].min())
print("Latest assignment:", assignments["assigned_at"].max())

# ==================================================
# 8. COMPLETION MESSAGE
# ==================================================

print("\nExperiment inspection completed.")
