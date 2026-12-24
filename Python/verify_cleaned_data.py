
import pandas as pd
import os

# ==================================================
# 1. PROJECT PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

DATA_DIR = os.path.join(PROJECT_DIR, "DataFiles")

# ==================================================
# 2. LOAD CLEANED DATASETS
# ==================================================

all_orders = pd.read_csv(
    os.path.join(DATA_DIR, "clean_orders_all.csv")
)

delivered = pd.read_csv(
    os.path.join(DATA_DIR, "clean_delivered_orders.csv")
)

refunds = pd.read_csv(
    os.path.join(DATA_DIR, "clean_refunds.csv")
)

print("===== CLEANED DATA VERIFICATION =====")

# ==================================================
# 3. CHECK DUPLICATE ORDER IDs
# ==================================================

print("\n1. Duplicate order IDs:")
print(all_orders["order_id"].duplicated().sum())

# ==================================================
# 4. CHECK TEST ORDERS
# ==================================================

print("\n2. Test orders remaining:")
print(
    all_orders["is_test"]
    .astype(str)
    .str.lower()
    .isin(["true", "1", "yes"])
    .sum()
)

# ==================================================
# 5. CHECK CITY NAMES
# ==================================================

print("\n3. City names:")
print(sorted(all_orders["city"].unique()))

# ==================================================
# 6. CHECK STATUSES
# ==================================================

print("\n4. Order statuses:")
print(all_orders["status"].value_counts())

# ==================================================
# 7. CHECK TIMESTAMP AVAILABILITY
# ==================================================

print("\n5. Missing IST timestamps:")
print(all_orders["created_at_ist"].isna().sum())

# ==================================================
# 8. CHECK DELIVERED DATASET
# ==================================================

print("\n6. Delivered dataset status:")
print(delivered["status"].value_counts())

# ==================================================
# 9. CHECK REFUND DATASET
# ==================================================

print("\n7. Refund dataset status:")
print(refunds["status"].value_counts())

# ==================================================
# 10. CHECK NEGATIVE REFUND GMV
# ==================================================

print("\n8. Refund GMV:")
print(refunds["gmv"].sum())

# ==================================================
# 11. COMPLETION MESSAGE
# ==================================================

print("\n===== VERIFICATION COMPLETED =====")
