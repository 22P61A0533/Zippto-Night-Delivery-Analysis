
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Delivery Analysis",
    page_icon="🌙",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "DataFiles"

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    night_day = pd.read_csv(
        DATA_DIR / "night_vs_day_profitability.csv"
    )

    city_hour = pd.read_csv(
        DATA_DIR / "unit_economics_by_city_hour.csv"
    )

    weekly = pd.read_csv(
        DATA_DIR / "experiment_weekly_results.csv"
    )

    experiment = pd.read_csv(
        DATA_DIR / "experiment_outcomes_summary.csv"
    )

    return night_day, city_hour, weekly, experiment


try:
    night_day, city_hour, weekly, experiment = load_data()

except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()

# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def rupees(value):
    return f"₹{value:,.2f}"


def percentage(value):
    return f"{value:.2f}%"


def normalize_group(value):
    return str(value).replace("_", " ").title()


# --------------------------------------------------
# PREPARE EXPERIMENT DATA
# --------------------------------------------------

experiment["group_label"] = (
    experiment["experiment_group"].apply(normalize_group)
)

weekly["experiment_week"] = pd.to_numeric(
    weekly["experiment_week"]
)

weekly["group_label"] = (
    weekly["experiment_group"].apply(normalize_group)
)

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🌙 Zippto Night Delivery Analysis")

st.subheader("Business Performance and Experiment Dashboard")

st.markdown(
    """
    Analysis period: **28 September 2026 – 22 November 2026**

    Cities: **Bengaluru, Mumbai, Gurugram and Hyderabad**

    Tools: **Python, SQL, SQLite and Streamlit**
    """
)

st.divider()

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("Dashboard Filters")

# CITY FILTER

st.sidebar.subheader("1. City Filter")

cities = sorted(night_day["city"].unique().tolist())

selected_cities = st.sidebar.multiselect(
    "Select Cities",
    options=cities,
    default=cities,
    key="city_filter_v2"
)

# If no city is selected, use all cities
if not selected_cities:
    selected_cities = cities

# DAY / NIGHT FILTER

st.sidebar.subheader("2. Delivery Period Filter")

periods = ["Day", "Night"]

selected_periods = st.sidebar.multiselect(
    "Select Delivery Period",
    options=periods,
    default=periods,
    key="period_filter_v2"
)

# If no period is selected, use both Day and Night
if not selected_periods:
    selected_periods = periods

# EXPERIMENT GROUP FILTER

st.sidebar.subheader("3. Experiment Group Filter")

groups = ["Control", "Free Delivery"]

selected_groups = st.sidebar.multiselect(
    "Select Experiment Group",
    options=groups,
    default=groups,
    key="experiment_filter_v2"
)

# If no experiment group is selected, use both groups
if not selected_groups:
    selected_groups = groups

# --------------------------------------------------
# APPLY FILTERS
# --------------------------------------------------

filtered_profit = night_day[
    (night_day["city"].isin(selected_cities))
    & (night_day["period"].isin(selected_periods))
].copy()

filtered_hours = city_hour[
    city_hour["city"].isin(selected_cities)
].copy()

filtered_experiment = experiment[
    experiment["group_label"].isin(selected_groups)
].copy()

filtered_weekly = weekly[
    weekly["group_label"].isin(selected_groups)
].copy()

# --------------------------------------------------
# KPI CALCULATIONS
# --------------------------------------------------

total_orders = filtered_profit[
    "delivered_orders"
].sum()

total_margin = filtered_profit[
    "total_contribution_margin"
].sum()

margin_per_order = (
    total_margin / total_orders
    if total_orders else 0
)

night_data = filtered_profit[
    filtered_profit["period"] == "Night"
]

day_data = filtered_profit[
    filtered_profit["period"] == "Day"
]

night_orders = night_data[
    "delivered_orders"
].sum()

night_margin = night_data[
    "total_contribution_margin"
].sum()

day_orders = day_data[
    "delivered_orders"
].sum()

day_margin = day_data[
    "total_contribution_margin"
].sum()

night_margin_per_order = (
    night_margin / night_orders
    if night_orders else 0
)

day_margin_per_order = (
    day_margin / day_orders
    if day_orders else 0
)

# --------------------------------------------------
# EXPERIMENT KPI CALCULATIONS
# --------------------------------------------------

control_rows = filtered_experiment[
    filtered_experiment["group_label"] == "Control"
]

free_rows = filtered_experiment[
    filtered_experiment["group_label"] == "Free Delivery"
]

if not control_rows.empty and not free_rows.empty:

    control = control_rows.iloc[0]
    free_delivery = free_rows.iloc[0]

    orders_lift = (
        free_delivery["average_orders_per_user"]
        / control["average_orders_per_user"] - 1
    ) * 100

    gmv_lift = (
        free_delivery["average_gmv_per_user"]
        / control["average_gmv_per_user"] - 1
    ) * 100

    free_margin_per_user = (
        free_delivery["contribution_margin_per_user"]
    )

else:
    orders_lift = None
    gmv_lift = None
    free_margin_per_user = None

# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.header("1. Overall Performance")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Delivered Orders",
    f"{total_orders:,.0f}"
)

col2.metric(
    "Contribution Margin",
    rupees(total_margin)
)

col3.metric(
    "Margin per Order",
    rupees(margin_per_order)
)

col4.metric(
    "Night Margin per Order",
    rupees(night_margin_per_order)
)

col5, col6, col7 = st.columns(3)

col5.metric(
    "Free Delivery Orders/User Lift",
    percentage(orders_lift)
    if orders_lift is not None else "N/A"
)

col6.metric(
    "Free Delivery GMV/User Lift",
    percentage(gmv_lift)
    if gmv_lift is not None else "N/A"
)

col7.metric(
    "Free Delivery Margin/User",
    rupees(free_margin_per_user)
    if free_margin_per_user is not None else "N/A"
)

st.caption(
    "Profitability KPIs respond to City and Delivery Period filters. "
    "Experiment KPIs respond to the Experiment Group filter. "
    "Experiment results are overall, not city-specific."
)

st.divider()

# --------------------------------------------------
# CITY-WISE DELIVERY PERFORMANCE
# --------------------------------------------------

st.header("2. City-wise Delivery Performance")

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        filtered_profit,
        x="city",
        y="delivered_orders",
        color="period",
        barmode="group",
        title="Delivered Orders by City and Period",
        labels={
            "city": "City",
            "delivered_orders": "Delivered Orders",
            "period": "Period"
        },
        text_auto=True
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with col2:

    fig = px.bar(
        filtered_profit,
        x="city",
        y="total_contribution_margin",
        color="period",
        barmode="group",
        title="Contribution Margin by City and Period",
        labels={
            "city": "City",
            "total_contribution_margin": "Contribution Margin (₹)",
            "period": "Period"
        },
        text_auto=".2s"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# --------------------------------------------------
# NIGHT VS DAY PROFITABILITY
# --------------------------------------------------

st.header("3. Night vs Day Profitability")

period_summary = (
    filtered_profit.groupby("period", as_index=False)
    .agg(
        delivered_orders=("delivered_orders", "sum"),
        total_contribution_margin=(
            "total_contribution_margin", "sum"
        )
    )
)

if not period_summary.empty:

    period_summary["margin_per_order"] = (
        period_summary["total_contribution_margin"]
        / period_summary["delivered_orders"]
    )

    fig = px.bar(
        period_summary,
        x="period",
        y="total_contribution_margin",
        color="period",
        title="Total Contribution Margin: Night vs Day",
        labels={
            "period": "Period",
            "total_contribution_margin": "Contribution Margin (₹)"
        },
        text_auto=".2s"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        period_summary,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No profitability data for the selected filters.")

# --------------------------------------------------
# CITY AND HOUR BAND ECONOMICS
# --------------------------------------------------

st.header("4. Unit Economics by City and Hour Band")

fig = px.bar(
    filtered_hours,
    x="hour_band",
    y="contribution_margin_per_order",
    color="city",
    barmode="group",
    title="Contribution Margin per Order by City and Hour Band",
    labels={
        "hour_band": "Hour Band",
        "contribution_margin_per_order": "Margin per Order (₹)",
        "city": "City"
    }
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.dataframe(
    filtered_hours[
        [
            "city",
            "hour_band",
            "delivered_orders",
            "total_contribution_margin",
            "contribution_margin_per_order"
        ]
    ],
    use_container_width=True,
    hide_index=True
)

st.divider()

# --------------------------------------------------
# EXPERIMENT RESULTS WITH TOTAL ROW
# --------------------------------------------------

st.header("5. Free Delivery Experiment")

st.caption(
    "Select Control, Free Delivery, or both using the sidebar filter."
)

experiment_display = filtered_experiment[
    [
        "experiment_group",
        "assigned_users",
        "converted_users",
        "night_orders",
        "total_night_gmv",
        "conversion_rate",
        "average_orders_per_user",
        "average_gmv_per_user",
        "total_contribution_margin",
        "contribution_margin_per_user"
    ]
].copy()

# CALCULATE TOTALS

total_assigned = experiment_display[
    "assigned_users"
].sum()

total_converted = experiment_display[
    "converted_users"
].sum()

total_night_orders = experiment_display[
    "night_orders"
].sum()

total_gmv = experiment_display[
    "total_night_gmv"
].sum()

total_experiment_margin = experiment_display[
    "total_contribution_margin"
].sum()

# CALCULATE WEIGHTED AVERAGES

total_conversion = (
    total_converted / total_assigned
    if total_assigned else 0
)

total_orders_per_user = (
    total_night_orders / total_assigned
    if total_assigned else 0
)

total_gmv_per_user = (
    total_gmv / total_assigned
    if total_assigned else 0
)

total_margin_per_user = (
    total_experiment_margin / total_assigned
    if total_assigned else 0
)

# CREATE TOTAL ROW

total_row = pd.DataFrame([{
    "experiment_group": "TOTAL",
    "assigned_users": total_assigned,
    "converted_users": total_converted,
    "night_orders": total_night_orders,
    "total_night_gmv": total_gmv,
    "conversion_rate": total_conversion,
    "average_orders_per_user": total_orders_per_user,
    "average_gmv_per_user": total_gmv_per_user,
    "total_contribution_margin": total_experiment_margin,
    "contribution_margin_per_user": total_margin_per_user
}])

# ADD TOTAL ROW TO TABLE

experiment_display = pd.concat(
    [experiment_display, total_row],
    ignore_index=True
)

st.subheader("Experiment Results Summary")

st.dataframe(
    experiment_display,
    use_container_width=True,
    hide_index=True
)

# --------------------------------------------------
# EXPERIMENT CHARTS
# --------------------------------------------------

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        filtered_experiment,
        x="group_label",
        y="night_orders",
        color="group_label",
        title="Night Orders: Control vs Free Delivery",
        labels={
            "group_label": "Experiment Group",
            "night_orders": "Night Orders"
        },
        text_auto=True
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with col2:

    fig = px.bar(
        filtered_experiment,
        x="group_label",
        y="contribution_margin_per_user",
        color="group_label",
        title="Contribution Margin per User",
        labels={
            "group_label": "Experiment Group",
            "contribution_margin_per_user": "Margin per User (₹)"
        },
        text_auto=".2f"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# --------------------------------------------------
# WEEKLY EXPERIMENT TRENDS
# --------------------------------------------------

st.header("6. Weekly Experiment Trends")

fig = px.line(
    filtered_weekly,
    x="experiment_week",
    y="orders_per_assigned_user",
    color="group_label",
    markers=True,
    title="Weekly Night Orders per Assigned User",
    labels={
        "experiment_week": "Experiment Week",
        "orders_per_assigned_user": "Orders per Assigned User",
        "group_label": "Experiment Group"
    }
)

st.plotly_chart(
    fig,
    use_container_width=True
)

fig = px.line(
    filtered_weekly,
    x="experiment_week",
    y="conversion_rate",
    color="group_label",
    markers=True,
    title="Weekly Conversion Rate",
    labels={
        "experiment_week": "Experiment Week",
        "conversion_rate": "Conversion Rate",
        "group_label": "Experiment Group"
    }
)

fig.update_yaxes(tickformat=".0%")

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()

# --------------------------------------------------
# BUSINESS CONCLUSION
# --------------------------------------------------

st.header("7. Business Conclusion")

st.markdown(
    """
    - Night delivery currently has negative contribution margin.
    - Daytime delivery has substantially higher contribution margin per order.
    - Night profitability varies considerably across the four cities.
    - Free delivery increased orders and GMV per assigned user.
    - Free delivery also resulted in lower contribution margin per user.
    - The observed conversion-rate difference was not statistically significant.

    **Recommendation:** Avoid a universal free-delivery rollout.
    Investigate city-level costs and conduct targeted experiments with
    contribution-margin guardrails.
    """
)

st.caption(
    "Source: Zippto Night Delivery Analysis project. "
    "Figures are based on the project's verified aggregated analysis outputs."
)
