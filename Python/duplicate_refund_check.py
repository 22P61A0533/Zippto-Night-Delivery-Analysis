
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

# 1. Investigate repeated order IDs
print("\n===== DUPLICATE ORDER ID INVESTIGATION =====")

duplicate_data = orders[
    orders.duplicated(subset=["order_id"], keep=False)
].sort_values("order_id")

group_sizes = duplicate_data.groupby("order_id").size()

print("\nRepeated order ID group sizes:")
print(group_sizes.value_counts().sort_index())

# Check whether repeated IDs have different information
check_columns = [
    "customer_id", "store_id", "rider_id", "city",
    "created_at", "source_system", "status",
    "gmv", "discount", "delivery_fee",
    "promised_minutes", "delivered_minutes", "is_test"
]

different_groups = []

for order_id, group in duplicate_data.groupby("order_id"):

    if group[check_columns].nunique(dropna=False).gt(1).any():
        different_groups.append(order_id)

print(
    "\nRepeated IDs with conflicting information:",
    len(different_groups)
)

print("\nFirst 10 conflicting order IDs:")
print(different_groups[:10])

if different_groups:
    print("\nSample conflicting records:")
    print(
        duplicate_data[
            duplicate_data["order_id"].isin(different_groups[:5])
        ].to_string(index=False)
    )

# 2. Investigate duplicate IDs by status
print("\n===== DUPLICATES BY STATUS =====")

print(
    duplicate_data.groupby("status")
    .size()
    .to_string()
)

# 3. Investigate refunds
print("\n===== REFUND LINK INVESTIGATION =====")

refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

original_ids = set(
    orders.loc[
        orders["status"] != "REFUNDED", "order_id"
    ]
)

refunds["original_exists"] = (
    refunds["original_order_id"].isin(original_ids)
)

print("Total refund rows:", len(refunds))

print(
    "Refunds with matching original order:",
    refunds["original_exists"].sum()
)

print(
    "Refunds without matching original order:",
    (~refunds["original_exists"]).sum()
)

print("\nSample refund links:")
print(
    refunds[
        ["order_id", "original_order_id", "gmv",
         "original_exists", "created_at"]
    ].head(10).to_string(index=False)
)

# 4. Check app timestamps
print("\n===== APP TIMESTAMP SAMPLES =====")

app_orders = orders[
    orders["source_system"] == "app"
]

print(
    app_orders[
        ["created_at", "source_system"]
    ].head(10).to_string(index=False)
)

print("\nInvestigation completed!")
