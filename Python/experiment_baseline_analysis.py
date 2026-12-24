
import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------------------------
# 1. SET PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "DataFiles"

# --------------------------------------------------
# 2. LOAD CUSTOMER AND EXPERIMENT DATA
# --------------------------------------------------

print("Loading customer and experiment data...")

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

data["signup_date"] = pd.to_datetime(
    data["signup_date"],
    errors="coerce"
)

# Convert signup dates into number of days since a fixed date.
data["signup_days"] = (
    data["signup_date"] - pd.Timestamp("2026-01-01")
).dt.days

# --------------------------------------------------
# 3. OVERALL SIGNUP DATE COMPARISON
# --------------------------------------------------

print("\n1. Overall signup date comparison")

summary = data.groupby("experiment_group")["signup_days"].agg(
    ["count", "mean", "std", "median", "min", "max"]
)

print(summary)

# --------------------------------------------------
# 4. STANDARDIZED MEAN DIFFERENCE
# --------------------------------------------------

free = data.loc[
    data["experiment_group"] == "free_delivery",
    "signup_days"
].dropna()

control = data.loc[
    data["experiment_group"] == "control",
    "signup_days"
].dropna()

pooled_std = np.sqrt(
    (free.std() ** 2 + control.std() ** 2) / 2
)

smd = (
    (free.mean() - control.mean()) / pooled_std
    if pooled_std else 0
)

print(f"\nStandardized mean difference: {smd:.4f}")

if abs(smd) < 0.1:
    print("Interpretation: Small difference in signup-date means.")
else:
    print("Interpretation: Signup-date difference may be meaningful.")

# --------------------------------------------------
# 5. SIGNUP DATE COMPARISON BY CITY
# --------------------------------------------------

print("\n2. Signup date comparison by city")

city_summary = data.groupby(
    ["city", "experiment_group"]
)["signup_days"].agg(
    ["count", "mean", "median"]
)

print(city_summary)

# --------------------------------------------------
# 6. QUARTILE COMPARISON
# --------------------------------------------------

print("\n3. Signup date quartiles")

quartiles = data.groupby(
    "experiment_group"
)["signup_days"].quantile(
    [0.25, 0.50, 0.75]
).unstack()

quartiles.columns = [
    "25th_percentile",
    "median",
    "75th_percentile"
]

print(quartiles)

# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

summary.to_csv(
    DATA_DIR / "experiment_signup_summary.csv"
)

city_summary.to_csv(
    DATA_DIR / "experiment_signup_by_city.csv"
)

quartiles.to_csv(
    DATA_DIR / "experiment_signup_quartiles.csv"
)

print("\nBaseline analysis completed.")
print("Three CSV reports have been saved in DataFiles.")

print("\nFiles created:")
print("1. experiment_signup_summary.csv")
print("2. experiment_signup_by_city.csv")
print("3. experiment_signup_quartiles.csv")
