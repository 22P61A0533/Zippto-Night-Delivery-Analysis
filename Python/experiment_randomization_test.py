
import pandas as pd
from pathlib import Path
from scipy.stats import chi2_contingency, mannwhitneyu

# ==================================================
# 0. PROJECT PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "DataFiles"

print("Loading experiment assignment data...")

# ==================================================
# 1. LOAD DATA
# ==================================================

assignments = pd.read_csv(
    DATA_DIR / "experiment_assignment.csv"
)

customers = pd.read_csv(
    DATA_DIR / "customers.csv"
)

data = assignments.merge(
    customers[["customer_id", "city", "signup_date"]],
    on="customer_id",
    how="left"
)

# --------------------------------------------------
# 2. CHECK GROUP SIZE
# --------------------------------------------------

print("\n1. Experiment group sizes")

group_counts = data["experiment_group"].value_counts()

print(group_counts)

# --------------------------------------------------
# 3. CITY BALANCE TEST
# --------------------------------------------------

print("\n2. City distribution statistical test")

city_table = pd.crosstab(
    data["city"],
    data["experiment_group"]
)

print(city_table)

chi2, p_value, degrees, expected = chi2_contingency(
    city_table
)

print(f"\nChi-square statistic: {chi2:.4f}")
print(f"P-value: {p_value:.4f}")

if p_value < 0.05:
    print("Result: Significant city imbalance detected.")
else:
    print("Result: No statistically significant city imbalance detected.")

# --------------------------------------------------
# 4. SIGNUP DATE BALANCE TEST
# --------------------------------------------------

print("\n3. Signup date balance test")

data["signup_date"] = pd.to_datetime(
    data["signup_date"],
    errors="coerce"
)

free_dates = data.loc[
    data["experiment_group"] == "free_delivery",
    "signup_date"
].dropna()

control_dates = data.loc[
    data["experiment_group"] == "control",
    "signup_date"
].dropna()

statistic, signup_p_value = mannwhitneyu(
    free_dates.astype("int64"),
    control_dates.astype("int64"),
    alternative="two-sided"
)

print(f"Free delivery median signup date: {free_dates.median()}")
print(f"Control median signup date: {control_dates.median()}")
print(f"Mann-Whitney U p-value: {signup_p_value:.4f}")

if signup_p_value < 0.05:
    print("Result: Signup date distributions differ significantly.")
else:
    print("Result: No statistically significant signup date difference.")

# --------------------------------------------------
# 5. FINAL SUMMARY
# --------------------------------------------------

print("\n4. Randomization check summary")

print("City balance p-value:", round(p_value, 4))
print("Signup date p-value:", round(signup_p_value, 4))

print("\nRandomization checks completed.")
