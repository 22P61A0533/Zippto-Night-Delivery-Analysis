
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

LAUNCH_DATE = "2026-09-28"
END_DATE = "2026-11-22"

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

print("Loading cleaned datasets...")

delivered = pd.read_csv(BASE_DIR / "clean_delivered_orders.csv")
refunds = pd.read_csv(BASE_DIR / "clean_refunds.csv")
raw_orders = pd.read_csv(BASE_DIR / "orders.csv")
assignments = pd.read_csv(BASE_DIR / "experiment_assignment.csv")

delivered["created_at_ist"] = pd.to_datetime(
    delivered["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

refunds["created_at_ist"] = pd.to_datetime(
    refunds["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

# --------------------------------------------------
# 3. FILTER LAUNCH-PERIOD DATA
# --------------------------------------------------

launch_start = pd.Timestamp(LAUNCH_DATE, tz="Asia/Kolkata")
launch_end = (
    pd.Timestamp(END_DATE, tz="Asia/Kolkata")
    + pd.Timedelta(days=1)
)

launch_orders = delivered[
    (delivered["created_at_ist"] >= launch_start)
    & (delivered["created_at_ist"] < launch_end)
].copy()

# --------------------------------------------------
# 4. NIGHT / DAY CLASSIFICATION
# --------------------------------------------------

launch_orders["hour"] = launch_orders["created_at_ist"].dt.hour

launch_orders["period"] = launch_orders["hour"].apply(
    lambda hour: "Night" if 0 <= hour <= 3 else "Day"
)

# --------------------------------------------------
# 5. LINK REFUNDS TO ORIGINAL ORDERS
# --------------------------------------------------

refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

original_orders = launch_orders[
    ["order_id", "city", "created_at_ist", "period", "gmv"]
].copy()

original_orders = original_orders.rename(
    columns={
        "city": "original_city",
        "created_at_ist": "original_created_at_ist",
        "period": "original_period",
        "gmv": "original_gmv"
    }
)

refunds_linked = refunds.merge(
    original_orders,
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

# --------------------------------------------------
# 6. STORE ANSWERS
# --------------------------------------------------

answers = []


def add_answer(question, answer, query_logic):
    answers.append({
        "question": question,
        "answer": answer,
        "query_logic": query_logic
    })


# Q1. Total delivered orders after cleaning

total_delivered = len(delivered)

add_answer(
    "Q1. Total delivered orders after cleaning",
    total_delivered,
    "COUNT(*) FROM clean_delivered_orders"
)


# Q2. Net GMV by city since launch

city_gmv = launch_orders.groupby("city")["gmv"].sum()

city_refunds = refunds_linked.groupby("original_city")["gmv"].sum()

city_net_gmv = city_gmv.add(city_refunds, fill_value=0)

city_net_gmv = city_net_gmv.sort_values(ascending=False)

for rank, (city, amount) in enumerate(city_net_gmv.items(), start=1):
    add_answer(
        f"Q2. Net GMV ranking - {city} (Rank {rank})",
        round(amount, 2),
        "Delivered GMV by city + linked negative refund GMV"
    )


# Q3. Night share of orders

night_orders = launch_orders[
    launch_orders["period"] == "Night"
]

night_count = len(night_orders)
total_launch_orders = len(launch_orders)

night_share = (
    night_count / total_launch_orders * 100
    if total_launch_orders else 0
)

add_answer(
    "Q3. Night share of orders since launch",
    f"{night_share:.2f}%",
    "Night delivered orders / total delivered orders * 100"
)


# Q4. Average order value

for period in ["Night", "Day"]:

    period_orders = launch_orders[
        launch_orders["period"] == period
    ]

    aov = (
        period_orders["gmv"].sum() / len(period_orders)
        if len(period_orders) else 0
    )

    add_answer(
        f"Q4. {period} average order value",
        round(aov, 2),
        f"SUM(GMV) / COUNT(orders) WHERE period = '{period}'"
    )


# Q5. On-time delivery percentage

for period in ["Night", "Day"]:

    period_orders = launch_orders[
        launch_orders["period"] == period
    ]

    on_time = (
        period_orders["delivered_minutes"]
        <= period_orders["promised_minutes"]
    )

    percentage = (
        on_time.sum() / len(period_orders) * 100
        if len(period_orders) else 0
    )

    add_answer(
        f"Q5. {period} on-time delivery percentage",
        f"{percentage:.2f}%",
        "COUNT(delivered_minutes <= promised_minutes) / "
        "COUNT(orders) * 100"
    )


# Q6. Contribution margin per order

profitability_file = BASE_DIR / "night_vs_day_profitability.csv"

if profitability_file.exists():

    profitability = pd.read_csv(profitability_file)

    for period in ["Night", "Day"]:

        period_data = profitability[
            profitability["period"].str.lower() == period.lower()
        ]

        if not period_data.empty:

            total_orders = period_data["delivered_orders"].sum()

            total_margin = period_data[
                "total_contribution_margin"
            ].sum()

            margin_per_order = (
                total_margin / total_orders
                if total_orders else 0
            )

            add_answer(
                f"Q6. {period} contribution margin per order",
                round(margin_per_order, 2),
                "SUM(total_contribution_margin) / "
                "SUM(delivered_orders)"
            )

else:
    print("Warning: night_vs_day_profitability.csv not found.")


# Q7. City with most negative night margin

city_hour_file = BASE_DIR / "unit_economics_by_city_hour.csv"

if city_hour_file.exists():

    city_hour = pd.read_csv(city_hour_file)

    night_city = city_hour[
        city_hour["hour_band"].str.lower() == "night"
    ].copy()

    worst_city_row = night_city.loc[
        night_city["contribution_margin_per_order"].idxmin()
    ]

    add_answer(
        "Q7. City with most negative night margin per order",
        f"{worst_city_row['city']} "
        f"(₹{worst_city_row['contribution_margin_per_order']:.2f})",
        "MIN(contribution_margin_per_order) WHERE hour_band = 'Night'"
    )

else:
    print("Warning: unit_economics_by_city_hour.csv not found.")


# Q8. Night repeat rate

night_customer_orders = night_orders.groupby("customer_id").size()

customers_with_night_orders = len(night_customer_orders)

repeat_customers = (night_customer_orders >= 2).sum()

repeat_rate = (
    repeat_customers / customers_with_night_orders * 100
    if customers_with_night_orders else 0
)

add_answer(
    "Q8. Night repeat customer rate",
    f"{repeat_rate:.2f}%",
    "Customers with 2+ night orders / customers with 1+ night order * 100"
)


# Q9. Refund rate for night and day

for period in ["Night", "Day"]:

    period_orders = launch_orders[
        launch_orders["period"] == period
    ]

    period_refunds = refunds_linked[
        refunds_linked["original_period"] == period
    ]

    gross_gmv = period_orders["gmv"].sum()

    refunded_gmv = abs(period_refunds["gmv"].sum())

    refund_rate = (
        refunded_gmv / gross_gmv * 100
        if gross_gmv else 0
    )

    add_answer(
        f"Q9. {period} refund rate",
        f"{refund_rate:.2f}%",
        "ABS(linked refund GMV) / delivered GMV * 100"
    )


# Q10. Duplicate rows removed

duplicate_rows_removed = raw_orders.duplicated(
    subset=["order_id"]
).sum()

add_answer(
    "Q10. Duplicate order rows removed",
    int(duplicate_rows_removed),
    "Count of repeated order_id rows after the first occurrence"
)


# Q11. Raw rows with UTC timestamps

utc_rows = (
    raw_orders["source_system"].astype(str).str.lower()
    == "legacy_pos"
).sum()

add_answer(
    "Q11. Raw rows with UTC timestamps",
    int(utc_rows),
    "COUNT(*) WHERE source_system = 'legacy_pos'"
)


# Q12. Experiment: night orders per assigned user

experiment_orders = launch_orders[
    launch_orders["period"] == "Night"
]

customer_night_counts = (
    experiment_orders.groupby("customer_id")
    .size()
    .rename("night_orders")
)

experiment_results = assignments.merge(
    customer_night_counts,
    left_on="customer_id",
    right_index=True,
    how="left"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

experiment_summary = experiment_results.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum")
)

experiment_summary["night_orders_per_user"] = (
    experiment_summary["night_orders"]
    / experiment_summary["assigned_users"]
)

print("\nExperiment results:")
print(experiment_summary)

if (
    "free_delivery" in experiment_summary.index
    and "control" in experiment_summary.index
):

    free_rate = experiment_summary.loc[
        "free_delivery", "night_orders_per_user"
    ]

    control_rate = experiment_summary.loc[
        "control", "night_orders_per_user"
    ]

    lift = (
        (free_rate - control_rate) / control_rate * 100
        if control_rate else 0
    )

    add_answer(
        "Q12. Night orders per assigned user - free delivery",
        round(free_rate, 4),
        "Free delivery night orders / all assigned free delivery users"
    )

    add_answer(
        "Q12. Night orders per assigned user - control",
        round(control_rate, 4),
        "Control night orders / all assigned control users"
    )

    add_answer(
        "Q12. Percentage lift in free delivery group",
        f"{lift:.2f}%",
        "(Free delivery rate - Control rate) / Control rate * 100"
    )

else:
    print("Warning: Expected experiment groups were not both found.")


# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

answers_df = pd.DataFrame(answers)

answers_path = BASE_DIR / "business_questions_answers.csv"

answers_df.to_csv(answers_path, index=False)

summary_path = BASE_DIR / "business_questions_summary.txt"

with open(summary_path, "w", encoding="utf-8") as file:

    file.write("ZIPPTO NIGHT DELIVERY ANALYSIS\n")
    file.write("M3 - BUSINESS QUESTIONS\n")
    file.write("=" * 55 + "\n\n")

    for _, row in answers_df.iterrows():

        file.write(f"{row['question']}\n")
        file.write(f"Answer: {row['answer']}\n")
        file.write(f"Query logic: {row['query_logic']}\n")
        file.write("-" * 55 + "\n")


print("\nM3 analysis completed.")

print(f"Answers saved to: {answers_path}")
print(f"Summary saved to: {summary_path}")

print("\nAll answers:")
print(answers_df.to_string(index=False))
