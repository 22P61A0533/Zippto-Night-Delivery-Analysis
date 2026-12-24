
import pandas as pd
import os

# --------------------------------------------------
# 1. SET PROJECT PATHS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

# Your actual folder name
DATA_DIR = os.path.join(PROJECT_DIR, "DataFiles")

ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")

# --------------------------------------------------
# 2. LOAD RAW DATA
# --------------------------------------------------

print("Loading original orders dataset...")

df = pd.read_csv(ORDERS_FILE)

raw_rows = len(df)

print(f"Original number of rows: {raw_rows:,}")

# --------------------------------------------------
# 3. CREATE DATA QUALITY REPORT
# --------------------------------------------------

report = []

def add_report(stage, rows, description):
    report.append({
        "Stage": stage,
        "Rows": rows,
        "Description": description
    })


add_report(
    "Original data",
    len(df),
    "Rows in the original orders.csv file"
)

# --------------------------------------------------
# 4. STANDARDIZE CITY NAMES
# --------------------------------------------------

print("\nStandardizing city names...")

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

original_cities = (
    df["city"].astype(str).str.strip().str.lower()
)

df["city"] = original_cities.map(city_mapping)

if df["city"].isna().any():
    unknown_cities = original_cities[df["city"].isna()]
    raise ValueError(
        "Some city names could not be standardized: "
        f"{unknown_cities.unique()}"
    )

print("City names standardized successfully.")

print("\nStandardized city counts:")
print(df["city"].value_counts())

# --------------------------------------------------
# 5. CONVERT ALL TIMESTAMPS TO IST
# --------------------------------------------------

print("\nConverting timestamps to IST...")

df["created_at_utc"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns, UTC]"
)

legacy_mask = df["source_system"].eq("legacy_pos")

legacy_dates = pd.to_datetime(
    df.loc[legacy_mask, "created_at"],
    errors="coerce",
    utc=True
)

df.loc[legacy_mask, "created_at_utc"] = legacy_dates

app_mask = df["source_system"].eq("app")

app_dates = pd.to_datetime(
    df.loc[app_mask, "created_at"],
    errors="coerce"
)

app_dates = (
    app_dates
    .dt.tz_localize("Asia/Kolkata")
    .dt.tz_convert("UTC")
)

df.loc[app_mask, "created_at_utc"] = app_dates

unknown_sources = ~df["source_system"].isin(
    ["app", "legacy_pos"]
)

if unknown_sources.any():
    raise ValueError(
        "Unknown source systems found: "
        f"{df.loc[unknown_sources, 'source_system'].unique()}"
    )

invalid_timestamps = df["created_at_utc"].isna().sum()

if invalid_timestamps > 0:
    raise ValueError(
        f"{invalid_timestamps} timestamps could not be converted."
    )

df["created_at_ist"] = (
    df["created_at_utc"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.strftime("%Y-%m-%dT%H:%M:%S%z")
)

print("All timestamps converted to IST successfully.")

# --------------------------------------------------
# 6. REMOVE DUPLICATE ORDER RECORDS
# --------------------------------------------------

print("\nRemoving duplicate order records...")

duplicate_rows = df.duplicated(
    subset=["order_id"],
    keep="first"
).sum()

df = df.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

print(f"Duplicate rows removed: {duplicate_rows:,}")
print(f"Rows remaining: {len(df):,}")

add_report(
    "After duplicate removal",
    len(df),
    f"Removed {duplicate_rows:,} duplicate order rows"
)

# --------------------------------------------------
# 7. REMOVE TEST ORDERS
# --------------------------------------------------

print("\nRemoving test orders...")

test_orders = (
    df["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

test_rows_removed = test_orders.sum()

df = df.loc[~test_orders].copy()

print(f"Test orders removed: {test_rows_removed:,}")
print(f"Rows remaining: {len(df):,}")

add_report(
    "After test-order removal",
    len(df),
    f"Removed {test_rows_removed:,} test-order rows"
)

# --------------------------------------------------
# 8. CREATE SEPARATE DATASETS
# --------------------------------------------------

print("\nCreating cleaned datasets...")

clean_orders_all = df.copy()

clean_delivered_orders = df[
    df["status"].eq("DELIVERED")
].copy()

clean_refunds = df[
    df["status"].eq("REFUNDED")
].copy()

# --------------------------------------------------
# 9. SAVE CLEANED DATASETS
# --------------------------------------------------

clean_orders_all.to_csv(
    os.path.join(DATA_DIR, "clean_orders_all.csv"),
    index=False
)

clean_delivered_orders.to_csv(
    os.path.join(DATA_DIR, "clean_delivered_orders.csv"),
    index=False
)

clean_refunds.to_csv(
    os.path.join(DATA_DIR, "clean_refunds.csv"),
    index=False
)

print("Cleaned datasets saved successfully.")

# --------------------------------------------------
# 10. COMPLETE DATA QUALITY REPORT
# --------------------------------------------------

add_report(
    "Final cleaned dataset",
    len(clean_orders_all),
    "Clean records including delivered, refunded and cancelled orders"
)

add_report(
    "Delivered orders",
    len(clean_delivered_orders),
    "Delivered orders only"
)

add_report(
    "Refund records",
    len(clean_refunds),
    "Refund records kept separately"
)

report_df = pd.DataFrame(report)

report_df.to_csv(
    os.path.join(DATA_DIR, "data_quality_report.csv"),
    index=False
)

# --------------------------------------------------
# 11. DISPLAY FINAL SUMMARY
# --------------------------------------------------

print("\n======================================")
print("       DATA CLEANING COMPLETED")
print("======================================")

print(f"Original rows:             {raw_rows:,}")
print(f"Duplicate rows removed:    {duplicate_rows:,}")
print(f"Test orders removed:       {test_rows_removed:,}")
print(f"Final cleaned rows:        {len(clean_orders_all):,}")

print("--------------------------------------")

print(f"Delivered orders:          {len(clean_delivered_orders):,}")
print(f"Refund records:            {len(clean_refunds):,}")

print("--------------------------------------")

print("Files created in DataFiles:")
print("1. clean_orders_all.csv")
print("2. clean_delivered_orders.csv")
print("3. clean_refunds.csv")
print("4. data_quality_report.csv")

print("======================================")
