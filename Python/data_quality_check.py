
import pandas as pd
import os

# --------------------------------------------------
# 1. SET PROJECT PATHS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "DataFiles")

# --------------------------------------------------
# 2. LOAD RAW DATA
# --------------------------------------------------

orders = pd.read_csv(
    os.path.join(DATA_DIR, "orders.csv")
)

print("\n========== 1. CITY SPELLINGS ==========")
print(orders["city"].value_counts(dropna=False).to_string())

print("\n========== 2. SOURCE SYSTEMS ==========")
print(orders["source_system"].value_counts().to_string())

print("\n========== 3. ORDER STATUSES ==========")
print(orders["status"].value_counts(dropna=False).to_string())

print("\n========== 4. TEST ORDERS ==========")
print(orders["is_test"].value_counts().to_string())

print("\n========== 5. DUPLICATE ORDER IDs ==========")
print(
    "Total duplicate rows:",
    orders.duplicated(subset=["order_id"]).sum()
)

print(
    "Duplicate order IDs:",
    orders.loc[
        orders.duplicated(subset=["order_id"], keep=False),
        "order_id"
    ].nunique()
)

print("\n========== 6. EXACT DUPLICATE ROWS ==========")
print(orders.duplicated().sum())

print("\n========== 7. TIMESTAMP FORMATS ==========")

timestamps = orders["created_at"].astype(str)

has_z = timestamps.str.endswith("Z")

has_offset = timestamps.str.contains(
    r"[+-]\d{2}:\d{2}$",
    regex=True
)

print("Timestamps ending in Z (UTC):", has_z.sum())
print("Timestamps with timezone offset:", has_offset.sum())
print("Timestamps without timezone:", (~(has_z | has_offset)).sum())

print("\nTimestamp formats by source system:")
print(
    pd.crosstab(
        orders["source_system"],
        has_z
    ).to_string()
)

print("\n========== 8. REFUND ANALYSIS ==========")

print(
    orders.groupby("status").agg(
        rows=("order_id", "size"),
        negative_gmv=("gmv", lambda x: (x < 0).sum()),
        positive_gmv=("gmv", lambda x: (x > 0).sum()),
        total_gmv=("gmv", "sum")
    ).to_string()
)

print("\nRefund sample:")

print(
    orders[orders["status"] == "REFUNDED"]
    .head(10)
    .to_string(index=False)
)

print("\n========== 9. DELIVERED ORDER CHECK ==========")

delivered = orders[
    orders["status"] == "DELIVERED"
]

print("Delivered rows:", len(delivered))

print(
    "Delivered rows with missing minutes:",
    delivered["delivered_minutes"].isna().sum()
)

print("\n========== 10. NEGATIVE VALUES ==========")

for column in ["gmv", "discount", "delivery_fee"]:
    print(
        column,
        "negative values:",
        (orders[column] < 0).sum()
    )

print("\n========== 11. CUSTOMER ID CHECK ==========")

print(
    "Unique customers in orders:",
    orders["customer_id"].nunique()
)

print("\n========== 12. COST BY HOUR ==========")

cost = pd.read_csv(
    os.path.join(DATA_DIR, "cost_rider_by_hour.csv")
)

print(cost.to_string(index=False))

print("\n========== DIAGNOSTIC COMPLETED ==========")
