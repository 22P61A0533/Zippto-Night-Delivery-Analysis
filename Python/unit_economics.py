
import pandas as pd
import json
import os

# ==================================================
# 1. PROJECT PATHS AND ANALYSIS PERIOD
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

DATA_DIR = os.path.join(PROJECT_DIR, "DataFiles")

DELIVERED_FILE = os.path.join(
    DATA_DIR, "clean_delivered_orders.csv"
)
REFUNDS_FILE = os.path.join(
    DATA_DIR, "clean_refunds.csv"
)
STORES_FILE = os.path.join(
    DATA_DIR, "stores.csv"
)
RIDER_COST_FILE = os.path.join(
    DATA_DIR, "cost_rider_by_hour.csv"
)
COST_FILE = os.path.join(
    DATA_DIR, "cost_sheet.json"
)

LAUNCH_DATE = pd.Timestamp("2026-09-28")
ANALYSIS_END_DATE = pd.Timestamp("2026-11-22")

# ==================================================
# 2. LOAD DATA
# ==================================================

print("Loading cleaned datasets...")

orders = pd.read_csv(DELIVERED_FILE)
refunds = pd.read_csv(REFUNDS_FILE)
stores = pd.read_csv(STORES_FILE)
rider_costs = pd.read_csv(RIDER_COST_FILE)

with open(COST_FILE, "r", encoding="utf-8") as file:
    cost_config = json.load(file)

# ==================================================
# 3. LOAD COST ASSUMPTIONS
# ==================================================

gross_margin_rate = cost_config["gross_margin_on_goods"]
packaging_cost = cost_config["packaging_cost_per_order"]
night_store_cost = cost_config[
    "night_store_cost_per_store_per_night_inr"
]

print("\nCost assumptions:")
print("Gross margin:", gross_margin_rate)
print("Packaging cost:", packaging_cost)
print("Night store cost:", night_store_cost)

# ==================================================
# 4. CONVERT TIMESTAMPS TO IST
# ==================================================

print("\nPreparing timestamps...")

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

refunds["created_at_ist"] = (
    pd.to_datetime(refunds["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# ==================================================
# 5. FILTER ANALYSIS PERIOD
# ==================================================

orders = orders[
    (orders["created_at_ist"].dt.date >= LAUNCH_DATE.date())
    & (orders["created_at_ist"].dt.date <= ANALYSIS_END_DATE.date())
].copy()

refunds = refunds[
    (refunds["created_at_ist"].dt.date >= LAUNCH_DATE.date())
    & (refunds["created_at_ist"].dt.date <= ANALYSIS_END_DATE.date())
].copy()

print(
    "\nAnalysis period:",
    LAUNCH_DATE.date(),
    "to",
    ANALYSIS_END_DATE.date()
)
print("Delivered orders since launch:", len(orders))

# ==================================================
# 6. EXTRACT DATE AND HOUR
# ==================================================

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

orders["hour_band"] = orders["hour"].apply(
    lambda hour: (
        "Night" if 0 <= hour < 4
        else "Early Morning" if 4 <= hour < 8
        else "Day" if 8 <= hour < 18
        else "Evening"
    )
)

# ==================================================
# 7. ADD RIDER COST
# ==================================================

orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders have no rider cost.")

# ==================================================
# 8. CALCULATE REVENUE AND VARIABLE COSTS
# ==================================================

orders["net_revenue_before_refunds"] = (
    gross_margin_rate
    * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = packaging_cost

orders["total_variable_cost"] = (
    orders["rider_cost_per_order"]
    + orders["packaging_cost"]
)

orders["contribution_before_refunds"] = (
    orders["net_revenue_before_refunds"]
    - orders["total_variable_cost"]
)

# ==================================================
# 9. MATCH REFUNDS TO ORIGINAL DELIVERED ORDERS
# ==================================================

print("\nCalculating refund impact...")

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

refunds = refunds[
    refunds["original_order_id"].isin(orders["order_id"])
].copy()

refunds["refund_revenue_impact"] = (
    gross_margin_rate * refunds["gmv"]
)

refund_impact = (
    refunds.groupby("original_order_id")[
        "refund_revenue_impact"
    ].sum()
)

orders["refund_impact"] = (
    orders["order_id"]
    .map(refund_impact)
    .fillna(0)
)

orders["net_revenue"] = (
    orders["net_revenue_before_refunds"]
    + orders["refund_impact"]
)

orders["contribution_before_store_cost"] = (
    orders["net_revenue"]
    - orders["total_variable_cost"]
)

print("Matched refund records:", len(refunds))

# ==================================================
# 10. IDENTIFY NIGHT-ENABLED STORES
# ==================================================

night_stores = stores[
    stores["night_enabled"].astype(str).str.lower() == "true"
].copy()

print("\nNight-enabled stores:")
print(night_stores.groupby("city").size())

# ==================================================
# 11. CREATE ALL STORE-NIGHTS
# ==================================================

print("\nCalculating night store costs...")

all_nights = pd.date_range(
    start=LAUNCH_DATE,
    end=ANALYSIS_END_DATE,
    freq="D"
).date

store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"],
        all_nights
    ],
    names=["store_id", "order_date"]
).to_frame(index=False)

store_nights = store_nights.merge(
    night_stores[["store_id", "city"]],
    on="store_id",
    how="left"
)

night_orders = orders[
    orders["hour_band"] == "Night"
].copy()

store_night_counts = (
    night_orders.groupby(["store_id", "order_date"])
    .size()
    .reset_index(name="night_orders")
)

store_nights = store_nights.merge(
    store_night_counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["night_orders"] = (
    store_nights["night_orders"]
    .fillna(0)
    .astype(int)
)

store_nights["store_cost"] = night_store_cost

store_nights["store_cost_per_order"] = (
    store_nights["store_cost"]
    / store_nights["night_orders"].replace(0, pd.NA)
).fillna(0)

store_nights["zero_order_night"] = (
    store_nights["night_orders"] == 0
)

store_nights.to_csv(
    os.path.join(DATA_DIR, "store_night_cost_details.csv"),
    index=False
)

# ==================================================
# 12. TOTAL NIGHT COST BY CITY
# ==================================================

city_night_cost = (
    store_nights.groupby("city")["store_cost"]
    .sum()
    .to_dict()
)

# ==================================================
# 13. CITY AND HOUR-BAND CONTRIBUTION
# ==================================================

print("\nCalculating contribution margin...")

summary = (
    orders.groupby(["city", "hour_band"])
    .agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        discounts=("discount", "sum"),
        delivery_fees=("delivery_fee", "sum"),
        revenue_before_refunds=(
            "net_revenue_before_refunds", "sum"
        ),
        refund_impact=("refund_impact", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_cost=("total_variable_cost", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
    .reset_index()
)

summary["night_store_cost"] = 0.0

night_mask = summary["hour_band"] == "Night"

summary.loc[night_mask, "night_store_cost"] = (
    summary.loc[night_mask, "city"]
    .map(city_night_cost)
    .fillna(0)
)

summary["total_cost"] = (
    summary["variable_cost"]
    + summary["night_store_cost"]
)

summary["total_contribution_margin"] = (
    summary["net_revenue"]
    - summary["total_cost"]
)

summary["contribution_margin_per_order"] = (
    summary["total_contribution_margin"]
    / summary["delivered_orders"]
)

summary["contribution_margin_percentage"] = (
    summary["total_contribution_margin"]
    / summary["net_revenue"].replace(0, pd.NA)
    * 100
)

summary.to_csv(
    os.path.join(DATA_DIR, "unit_economics_by_city_hour.csv"),
    index=False
)

# ==================================================
# 14. NIGHT VS DAY PROFITABILITY
# ==================================================

orders["period"] = orders["hour_band"].apply(
    lambda x: "Night" if x == "Night" else "Day"
)

night_day = (
    orders.groupby(["city", "period"])
    .agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
    .reset_index()
)

night_day["night_store_cost"] = 0.0

night_mask = night_day["period"] == "Night"

night_day.loc[night_mask, "night_store_cost"] = (
    night_day.loc[night_mask, "city"]
    .map(city_night_cost)
    .fillna(0)
)

night_day["total_contribution_margin"] = (
    night_day["contribution_before_store_cost"]
    - night_day["night_store_cost"]
)

night_day["contribution_margin_per_order"] = (
    night_day["total_contribution_margin"]
    / night_day["delivered_orders"]
)

night_day.to_csv(
    os.path.join(DATA_DIR, "night_vs_day_profitability.csv"),
    index=False
)

# ==================================================
# 15. NIGHT STORE COST SUMMARY
# ==================================================

store_cost_summary = (
    store_nights.groupby("city")
    .agg(
        night_enabled_stores=("store_id", "nunique"),
        total_store_nights=("store_id", "count"),
        zero_order_store_nights=("zero_order_night", "sum"),
        total_night_store_cost=("store_cost", "sum")
    )
    .reset_index()
)

store_cost_summary.to_csv(
    os.path.join(DATA_DIR, "night_store_cost_summary.csv"),
    index=False
)

# ==================================================
# 16. DISPLAY RESULTS
# ==================================================

print("\n==========================================")
print("       UNIT ECONOMICS ANALYSIS")
print("==========================================")

print(
    "\nAnalysis period:",
    LAUNCH_DATE.date(),
    "to",
    ANALYSIS_END_DATE.date()
)
print("Number of nights:", len(all_nights))

print("\nContribution by city and hour band:")

print(
    summary[
        [
            "city",
            "hour_band",
            "delivered_orders",
            "net_revenue",
            "total_cost",
            "total_contribution_margin",
            "contribution_margin_per_order"
        ]
    ].round(2).to_string(index=False)
)

print("\nNight vs Day profitability:")

print(
    night_day[
        [
            "city",
            "period",
            "delivered_orders",
            "total_contribution_margin",
            "contribution_margin_per_order"
        ]
    ].round(2).to_string(index=False)
)

print("\nNight store cost summary:")

print(store_cost_summary.to_string(index=False))

print("\nTotal night store cost:")
print(f"₹{store_nights['store_cost'].sum():,.2f}")

print("\n==========================================")
print("       ANALYSIS COMPLETED")
print("==========================================")

print("\nFiles created:")
print("1. unit_economics_by_city_hour.csv")
print("2. night_vs_day_profitability.csv")
print("3. night_store_cost_summary.csv")
print("4. store_night_cost_details.csv")
