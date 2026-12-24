
import pandas as pd
import numpy as np
from scipy import stats
import json
from pathlib import Path

# ==================================================
# 0. PROJECT PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "DataFiles"

print("Loading experiment, order, refund and cost data...")

# ==================================================
# 1. LOAD DATA
# ==================================================

assignments = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
orders = pd.read_csv(DATA_DIR / "clean_delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "clean_refunds.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_costs = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")

with open(DATA_DIR / "cost_sheet.json", "r") as file:
    cost_settings = json.load(file)

GROSS_MARGIN = cost_settings["gross_margin_on_goods"]
PACKAGING_COST = cost_settings["packaging_cost_per_order"]
NIGHT_STORE_COST = cost_settings[
    "night_store_cost_per_store_per_night_inr"
]

# Analysis period: 28 September to 22 November 2026
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
end_date = pd.Timestamp("2026-11-23", tz="Asia/Kolkata")

# Convert timestamps to IST
for df in [orders, refunds]:
    df["created_at_ist"] = (
        pd.to_datetime(df["created_at_ist"], utc=True)
        .dt.tz_convert("Asia/Kolkata")
    )

# ==================================================
# 2. PREPARE NIGHT DELIVERED ORDERS
# ==================================================

orders = orders[
    (orders["created_at_ist"] >= launch_date)
    & (orders["created_at_ist"] < end_date)
    & (orders["created_at_ist"].dt.hour.isin([0, 1, 2, 3]))
].copy()

orders = orders.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

print("Night orders since launch:", len(orders))

# ==================================================
# 3. CALCULATE REFUND IMPACT
# ==================================================

refunds = refunds[
    (refunds["created_at_ist"] >= launch_date)
    & (refunds["created_at_ist"] < end_date)
].copy()

# Refund IDs end in -R.
refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(
        r"-R$", "", regex=True
    )
)

refund_impact = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .reset_index()
)

refund_impact["refund_revenue_impact"] = (
    refund_impact["gmv"] * GROSS_MARGIN
)

orders = orders.merge(
    refund_impact[
        ["original_order_id", "refund_revenue_impact"]
    ],
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

orders["refund_revenue_impact"] = (
    orders["refund_revenue_impact"].fillna(0)
)

# ==================================================
# 4. CALCULATE REVENUE AND VARIABLE COSTS
# ==================================================

orders["net_revenue_before_refunds"] = (
    (orders["gmv"] - orders["discount"]) * GROSS_MARGIN
    + orders["delivery_fee"]
)

orders["net_revenue"] = (
    orders["net_revenue_before_refunds"]
    + orders["refund_revenue_impact"]
)

# Find the hour and rider-cost columns
hour_col = next(
    col for col in rider_costs.columns
    if col.lower() == "hour"
)

cost_col = next(
    col for col in rider_costs.columns
    if "cost" in col.lower()
)

rider_costs[hour_col] = pd.to_numeric(
    rider_costs[hour_col]
)

orders = orders.merge(
    rider_costs[[hour_col, cost_col]],
    left_on="hour",
    right_on=hour_col,
    how="left",
    validate="many_to_one"
)

if orders[cost_col].isna().any():
    raise ValueError("Some orders do not have a rider cost.")

orders["rider_cost"] = orders[cost_col]
orders["packaging_cost"] = PACKAGING_COST

orders["contribution_before_store_cost"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - orders["packaging_cost"]
)

# ==================================================
# 5. ALLOCATE NIGHT STORE COST
# ==================================================

stores["night_enabled"] = (
    stores["night_enabled"]
    .astype(str)
    .str.lower()
    .isin(["true", "1", "yes"])
)

night_stores = stores[
    stores["night_enabled"]
][["store_id"]].copy()

# All 56 nights in the analysis period
analysis_dates = pd.date_range(
    start="2026-09-28",
    end="2026-11-22",
    freq="D"
).date

store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"],
        analysis_dates
    ],
    names=["store_id", "order_date"]
).to_frame(index=False)

# Count all night orders in each store-night
store_night_orders = (
    orders.groupby(["store_id", "order_date"])
    .size()
    .reset_index(name="total_store_night_orders")
)

store_nights = store_nights.merge(
    store_night_orders,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["total_store_night_orders"] = (
    store_nights["total_store_night_orders"].fillna(0)
)

# Allocate each store-night cost equally across its orders.
# Zero-order store-nights retain their full cost.
store_nights["store_night_cost"] = NIGHT_STORE_COST

orders = orders.merge(
    store_nights[
        ["store_id", "order_date", "total_store_night_orders"]
    ],
    on=["store_id", "order_date"],
    how="left"
)

orders["allocated_store_cost"] = np.where(
    orders["total_store_night_orders"] > 0,
    NIGHT_STORE_COST / orders["total_store_night_orders"],
    0
)

# ==================================================
# 6. CALCULATE ONE ROW PER ASSIGNED USER
# ==================================================

user_metrics = (
    orders.groupby(["customer_id", "experiment_group"])
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        ),
        allocated_store_cost=("allocated_store_cost", "sum")
    )
    .reset_index()
)

user_metrics = assignments[
    ["customer_id", "experiment_group"]
].merge(
    user_metrics,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

numeric_columns = [
    "night_orders",
    "night_gmv",
    "contribution_before_store_cost",
    "allocated_store_cost"
]

user_metrics[numeric_columns] = (
    user_metrics[numeric_columns].fillna(0)
)

user_metrics["converted"] = (
    user_metrics["night_orders"] > 0
).astype(int)

user_metrics["contribution_margin"] = (
    user_metrics["contribution_before_store_cost"]
    - user_metrics["allocated_store_cost"]
)

user_metrics["contribution_per_user"] = (
    user_metrics["contribution_margin"]
)

# ==================================================
# 7. OVERALL EXPERIMENT SUMMARY
# ==================================================

summary = (
    user_metrics.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        converted_users=("converted", "sum"),
        night_orders=("night_orders", "sum"),
        total_night_gmv=("night_gmv", "sum"),
        average_orders_per_user=("night_orders", "mean"),
        conversion_rate=("converted", "mean"),
        average_gmv_per_user=("night_gmv", "mean"),
        total_contribution_margin=(
            "contribution_margin", "sum"
        ),
        contribution_margin_per_user=(
            "contribution_per_user", "mean"
        )
    )
)

summary["aov"] = (
    summary["total_night_gmv"] / summary["night_orders"]
)

print("\n1. Overall experiment results")
print(summary.round(4))

# ==================================================
# 8. STATISTICAL TESTS AND 95% CONFIDENCE INTERVALS
# ==================================================

control = user_metrics[
    user_metrics["experiment_group"] == "control"
]

treatment = user_metrics[
    user_metrics["experiment_group"] == "free_delivery"
]


def welch_comparison(control_values, treatment_values):
    """Welch t-test and 95% CI for treatment minus control."""

    control_values = np.asarray(control_values, dtype=float)
    treatment_values = np.asarray(treatment_values, dtype=float)

    difference = (
        treatment_values.mean() - control_values.mean()
    )

    test = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False
    )

    n1 = len(treatment_values)
    n0 = len(control_values)

    v1 = treatment_values.var(ddof=1) / n1
    v0 = control_values.var(ddof=1) / n0

    standard_error = np.sqrt(v1 + v0)

    degrees_freedom = (
        (v1 + v0) ** 2
        / (
            (v1 ** 2 / (n1 - 1))
            + (v0 ** 2 / (n0 - 1))
        )
    )

    critical_value = stats.t.ppf(
        0.975, degrees_freedom
    )

    lower = difference - critical_value * standard_error
    upper = difference + critical_value * standard_error

    return difference, lower, upper, test.pvalue


# Conversion rate: difference in proportions
conversion_table = pd.crosstab(
    user_metrics["experiment_group"],
    user_metrics["converted"]
).reindex(
    index=["control", "free_delivery"],
    columns=[0, 1],
    fill_value=0
)

chi2, conversion_p, _, _ = stats.chi2_contingency(
    conversion_table,
    correction=False
)

control_conversion = control["converted"].mean()
treatment_conversion = treatment["converted"].mean()

conversion_difference = (
    treatment_conversion - control_conversion
)

conversion_se = np.sqrt(
    control_conversion * (1 - control_conversion)
    / len(control)
    +
    treatment_conversion * (1 - treatment_conversion)
    / len(treatment)
)

conversion_ci = (
    conversion_difference - 1.96 * conversion_se,
    conversion_difference + 1.96 * conversion_se
)

# User-level comparisons
metrics_to_test = {
    "Orders per assigned user": "night_orders",
    "GMV per assigned user": "night_gmv",
    "Contribution margin per assigned user": (
        "contribution_per_user"
    )
}

test_results = []

for label, column in metrics_to_test.items():

    difference, lower, upper, p_value = welch_comparison(
        control[column],
        treatment[column]
    )

    test_results.append({
        "metric": label,
        "control_mean": control[column].mean(),
        "treatment_mean": treatment[column].mean(),
        "difference": difference,
        "ci_lower": lower,
        "ci_upper": upper,
        "p_value": p_value
    })

# AOV comparison using each converted user's average order value.
# This avoids treating multiple orders from the same customer
# as independent observations.
user_aov = (
    orders.groupby(["customer_id", "experiment_group"])
    .agg(
        user_gmv=("gmv", "sum"),
        user_orders=("order_id", "count")
    )
    .reset_index()
)

user_aov["average_order_value"] = (
    user_aov["user_gmv"] / user_aov["user_orders"]
)

control_aov = user_aov.loc[
    user_aov["experiment_group"] == "control",
    "average_order_value"
]

treatment_aov = user_aov.loc[
    user_aov["experiment_group"] == "free_delivery",
    "average_order_value"
]

difference, lower, upper, p_value = welch_comparison(
    control_aov,
    treatment_aov
)

test_results.append({
    "metric": "Average user-level AOV",
    "control_mean": control_aov.mean(),
    "treatment_mean": treatment_aov.mean(),
    "difference": difference,
    "ci_lower": lower,
    "ci_upper": upper,
    "p_value": p_value
})

test_results = pd.DataFrame(test_results)

print("\n2. Statistical tests")
print(f"Conversion p-value: {conversion_p:.8f}")
print(
    "Conversion difference (percentage points): "
    f"{conversion_difference * 100:.4f}"
)
print(
    "Conversion 95% CI (percentage points): "
    f"({conversion_ci[0] * 100:.4f}, "
    f"{conversion_ci[1] * 100:.4f})"
)

print("\nUser-level metric comparisons")
print(test_results.round(6).to_string(index=False))

# ==================================================
# 9. TREATMENT LIFT
# ==================================================

control_metrics = summary.loc["control"]
treatment_metrics = summary.loc["free_delivery"]

print("\n3. Free-delivery treatment lift")

for metric in [
    "conversion_rate",
    "average_orders_per_user",
    "aov",
    "average_gmv_per_user",
    "contribution_margin_per_user"
]:

    control_value = control_metrics[metric]
    treatment_value = treatment_metrics[metric]

    if control_value != 0:
        lift = (
            (treatment_value - control_value)
            / abs(control_value)
        ) * 100
    else:
        lift = np.nan

    print(f"{metric}: {lift:.2f}%")

# ==================================================
# 10. WEEKLY NOVELTY EFFECT
# ==================================================

orders["experiment_week"] = (
    (
        orders["created_at_ist"].dt.date
        - launch_date.date()
    ).apply(lambda days: days.days // 7 + 1)
)

weekly_order_metrics = (
    orders.groupby(
        ["experiment_group", "experiment_week"]
    )
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum")
    )
    .reset_index()
)

weekly_converters = (
    orders.groupby(
        ["experiment_group", "experiment_week"]
    )["customer_id"]
    .nunique()
    .reset_index(name="converted_users")
)

weeks = pd.MultiIndex.from_product(
    [
        ["control", "free_delivery"],
        range(1, 9)
    ],
    names=["experiment_group", "experiment_week"]
).to_frame(index=False)

weekly_results = weeks.merge(
    weekly_order_metrics,
    on=["experiment_group", "experiment_week"],
    how="left"
).merge(
    weekly_converters,
    on=["experiment_group", "experiment_week"],
    how="left"
).fillna(0)

weekly_results["assigned_users"] = (
    weekly_results["experiment_group"].map(
        assignments.groupby("experiment_group")[
            "customer_id"
        ].count()
    )
)

weekly_results["orders_per_assigned_user"] = (
    weekly_results["night_orders"]
    / weekly_results["assigned_users"]
)

weekly_results["conversion_rate"] = (
    weekly_results["converted_users"]
    / weekly_results["assigned_users"]
)

weekly_results["gmv_per_assigned_user"] = (
    weekly_results["night_gmv"]
    / weekly_results["assigned_users"]
)

weekly_pivot = weekly_results.pivot(
    index="experiment_week",
    columns="experiment_group",
    values="orders_per_assigned_user"
)

weekly_pivot["free_delivery_lift_pct"] = (
    (
        weekly_pivot["free_delivery"]
        - weekly_pivot["control"]
    )
    / weekly_pivot["control"]
) * 100

print("\n4. Weekly novelty-effect analysis")
print(weekly_pivot.round(4))

print("\nWeekly conversion rates")
weekly_conversion = weekly_results.pivot(
    index="experiment_week",
    columns="experiment_group",
    values="conversion_rate"
)

print(weekly_conversion.round(4))

# ==================================================
# 11. SAVE REPORTS
# ==================================================

summary.to_csv(DATA_DIR / "experiment_outcomes_summary.csv")

test_results.to_csv(
    DATA_DIR / "experiment_statistical_tests.csv",
    index=False
)

weekly_results.to_csv(
    DATA_DIR / "experiment_weekly_results.csv",
    index=False
)

user_metrics.to_csv(
    DATA_DIR / "experiment_user_level_metrics.csv",
    index=False
)

print("\nExperiment outcome analysis completed.")
print("Four CSV reports have been saved in DataFiles.")
