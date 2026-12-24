
import pandas as pd
import os

# ==================================================
# 1. PROJECT PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "DataFiles")

# ==================================================
# 2. LOAD RAW DATA
# ==================================================

df = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"))

# ==================================================
# 3. STANDARDISE CITY NAMES TEMPORARILY
# ==================================================

city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df["city_clean"] = (
    df["city"].str.strip().str.lower().map(city_mapping)
)

# ==================================================
# 4. CONVERT TIMESTAMPS TO IST
# ==================================================

legacy = df["source_system"].eq("legacy_pos")
app = df["source_system"].eq("app")

# Initialize the column with the IST timezone.
# This prevents the pandas FutureWarning.

df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# Legacy timestamps are UTC.
df.loc[legacy, "created_at_ist"] = (
    pd.to_datetime(df.loc[legacy, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# App timestamps are already IST but have no timezone information.
df.loc[app, "created_at_ist"] = (
    pd.to_datetime(df.loc[app, "created_at"])
    .dt.tz_localize("Asia/Kolkata")
)

# ==================================================
# 5. FIND REPEATED ORDER IDs
# ==================================================

duplicates = df[
    df.duplicated("order_id", keep=False)
].copy()

print("\n===== SOURCE SYSTEM COMBINATIONS =====")

print(
    duplicates.groupby("order_id")["source_system"]
    .agg(lambda x: "/".join(sorted(x)))
    .value_counts()
)

# ==================================================
# 6. DEFINE FIELDS TO COMPARE
# ==================================================

compare_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

conflicting_orders = []
timestamp_mismatches = []

# ==================================================
# 7. COMPARE DUPLICATE ORDER PAIRS
# ==================================================

for order_id, group in duplicates.groupby("order_id"):

    if len(group) != 2:
        continue

    # Compare actual business information
    if group[compare_columns].nunique(dropna=False).gt(1).any():
        conflicting_orders.append(order_id)

    # Compare timestamps after IST conversion
    if group["created_at_ist"].nunique(dropna=False) > 1:
        timestamp_mismatches.append(order_id)

# ==================================================
# 8. FINAL VERIFICATION
# ==================================================

print("\n===== FINAL VERIFICATION =====")

print("Repeated order IDs:", duplicates["order_id"].nunique())

print(
    "Orders with business-field differences:",
    len(conflicting_orders)
)

print(
    "Orders with timestamp differences after IST conversion:",
    len(timestamp_mismatches)
)

print("\nFirst 10 business-field mismatches:")
print(conflicting_orders[:10])

print("\nFirst 10 timestamp mismatches:")
print(timestamp_mismatches[:10])

# ==================================================
# 9. STATUS CONSISTENCY
# ==================================================

print("\n===== STATUS CONSISTENCY =====")

status_conflicts = (
    duplicates.groupby("order_id")["status"].nunique().gt(1).sum()
)

print("Duplicate IDs with different statuses:", status_conflicts)

# ==================================================
# 10. COMPLETION MESSAGE
# ==================================================

print("\nVerification completed!")
