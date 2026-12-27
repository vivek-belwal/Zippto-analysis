
from pathlib import Path
import pandas as pd
import json
import math

# ============================================================
# ZIPPTO NIGHT DELIVERY - COMPLETE BUSINESS ANALYSIS
# ============================================================

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")
TIMEZONE = "Asia/Kolkata"

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}


def heading(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def show_table(df, title):
    print(f"\n{title}")
    if df.empty:
        print("No records found.")
    else:
        print(df.to_string(index=False))


def clean_city(series):
    original = series.astype(str).str.strip()
    mapped = original.str.lower().map(CITY_MAP)
    return mapped.fillna(original.str.title())


def is_true(series):
    return series.astype(str).str.strip().str.lower().isin(
        ["true", "1", "yes", "y"]
    )


def parse_timestamp(value, source):
    if pd.isna(value):
        return pd.NaT

    value = str(value).strip()

    if source == "legacy_pos" or value.endswith("Z"):
        try:
            return (
                pd.to_datetime(value, utc=True)
                .tz_convert(TIMEZONE)
                .tz_localize(None)
            )
        except Exception:
            return pd.NaT

    return pd.to_datetime(value, errors="coerce")


answers = []


def add_answer(number, question, answer, logic):
    answers.append({
        "Question": number,
        "Business Question": question,
        "Answer": answer,
        "Calculation Logic": logic
    })


# ============================================================
# 1. LOAD DATA
# ============================================================

heading("1. LOADING DATA")

required_files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json"
]

for filename in required_files:
    if not (RAW / filename).exists():
        raise FileNotFoundError(
            f"File not found: {RAW / filename}"
        )

raw = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
assignment = pd.read_csv(RAW / "experiment_assignment.csv")
rider_costs = pd.read_csv(RAW / "cost_rider_by_hour.csv")

with open(RAW / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_config = json.load(f)

raw_count = len(raw)

print("Raw orders:", f"{raw_count:,}")
print("Customers:", f"{len(customers):,}")
print("Stores:", f"{len(stores):,}")
print("Riders:", f"{len(riders):,}")
print("Experiment users:", f"{len(assignment):,}")


# ============================================================
# 2. DATA CLEANING
# ============================================================

heading("2. DATA CLEANING")

orders = raw.copy()

utc_rows = (
    orders["created_at"].astype(str).str.strip().str.endswith("Z").sum()
)

legacy_rows = (
    orders["source_system"].astype(str).str.lower().eq("legacy_pos").sum()
)

app_rows = (
    orders["source_system"].astype(str).str.lower().eq("app").sum()
)

# Fast vectorized timestamp conversion into IST

utc_mask = (
    orders["source_system"].astype(str).str.lower().eq("legacy_pos")
    | orders["created_at"].astype(str).str.strip().str.endswith("Z")
)

orders["created_at_ist"] = pd.NaT

# UTC timestamps -> IST
orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True,
        errors="coerce",
        format="mixed"
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps are already in IST
orders.loc[~utc_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[~utc_mask, "created_at"],
    errors="coerce",
    format="mixed"
)


# Clean city names.
original_cities = orders["city"].astype(str).str.strip()
orders["city"] = clean_city(orders["city"])

city_rows_changed = (
    original_cities != orders["city"].astype(str)
).sum()

# Clean status and test flag.
orders["status"] = orders["status"].astype(str).str.strip().str.upper()
orders["is_test_clean"] = is_true(orders["is_test"])

# Convert numeric columns.
numeric_columns = [
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes"
]

for col in numeric_columns:
    orders[col] = pd.to_numeric(orders[col], errors="coerce")

# Remove invalid timestamps.
orders = orders.dropna(subset=["created_at_ist"]).copy()

# Remove duplicate order IDs.
duplicate_rows_removed = orders["order_id"].duplicated().sum()

orders = (
    orders.sort_values(["order_id", "source_system"])
    .drop_duplicates(subset=["order_id"], keep="first")
    .copy()
)

# Add time columns.
orders["order_hour"] = orders["created_at_ist"].dt.hour
orders["order_date"] = orders["created_at_ist"].dt.date

orders["time_category"] = orders["order_hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

orders.to_csv(
    PROCESSED / "orders_cleaned_final.csv",
    index=False
)

print("Duplicate rows removed:", f"{duplicate_rows_removed:,}")
print("Cleaned rows:", f"{len(orders):,}")
print("UTC timestamp rows:", f"{utc_rows:,}")
print("legacy_pos rows:", f"{legacy_rows:,}")
print("app rows:", f"{app_rows:,}")
print("City values corrected:", f"{city_rows_changed:,}")


# ============================================================
# 3. DELIVERED ORDERS AND REFUNDS
# ============================================================

heading("3. DELIVERED ORDERS AND REFUNDS")

test_count = orders["is_test_clean"].sum()

business_orders = orders[
    ~orders["is_test_clean"]
].copy()

delivered = business_orders[
    business_orders["status"] == "DELIVERED"
].copy()

refunds = business_orders[
    business_orders["status"] == "REFUNDED"
].copy()

cancelled_count = (
    business_orders["status"] == "CANCELLED"
).sum()

# Refund ID example: O123456-R
refunds["original_order_id"] = (
    refunds["order_id"].astype(str)
    .str.replace(r"-R$", "", regex=True)
)

# Link refunds with original delivered orders.
refund_link = refunds.merge(
    delivered[
        [
            "order_id",
            "city",
            "created_at_ist",
            "time_category",
            "order_date"
        ]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original")
)

# Sum refunds by original order.
refund_by_order = (
    refund_link.groupby("original_order_id", as_index=False)
    .agg(refund_gmv=("gmv", "sum"))
)

delivered = delivered.merge(
    refund_by_order,
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0)

# Refund values are already negative.
delivered["net_gmv"] = (
    delivered["gmv"] + delivered["refund_gmv"]
)

since_launch = delivered[
    delivered["created_at_ist"] >= LAUNCH_DATE
].copy()

delivered.to_csv(
    PROCESSED / "delivered_orders_final.csv",
    index=False
)

print("Test orders excluded:", f"{test_count:,}")
print("Cancelled orders:", f"{cancelled_count:,}")
print("Delivered orders:", f"{len(delivered):,}")
print("Refund rows after deduplication:", f"{len(refunds):,}")
print("Linked refund rows:", f"{len(refund_link):,}")
print("Delivered orders since launch:", f"{len(since_launch):,}")


# ============================================================
# 4. COST CALCULATION
# ============================================================

heading("4. COST AND REVENUE CALCULATION")

gross_margin_rate = float(
    cost_config["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_config["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_config["night_store_cost_per_store_per_night_inr"]
)

rider_costs["hour"] = pd.to_numeric(rider_costs["hour"])
rider_costs["rider_cost_per_order"] = pd.to_numeric(
    rider_costs["rider_cost_per_order"]
)

rider_cost_map = dict(
    zip(
        rider_costs["hour"],
        rider_costs["rider_cost_per_order"]
    )
)

delivered["rider_cost"] = delivered["order_hour"].map(
    rider_cost_map
)

if delivered["rider_cost"].isna().any():
    raise ValueError("Some order hours do not have rider cost data.")

# Net revenue = 22% of (net GMV - discount) + delivery fee.
delivered["net_revenue"] = (
    gross_margin_rate
    * (
        delivered["net_gmv"]
        - delivered["discount"].fillna(0)
    )
    + delivered["delivery_fee"].fillna(0)
)

delivered["variable_cost"] = (
    delivered["rider_cost"] + packaging_cost
)

delivered["variable_contribution"] = (
    delivered["net_revenue"] - delivered["variable_cost"]
)

since_launch = delivered[
    delivered["created_at_ist"] >= LAUNCH_DATE
].copy()


# ============================================================
# 5. STORE NIGHT FIXED COST
# Include zero-order store nights.
# ============================================================

heading("5. NIGHT STORE FIXED COST")

stores["city"] = clean_city(stores["city"])
stores["night_enabled_clean"] = is_true(stores["night_enabled"])

night_stores = stores[
    stores["night_enabled_clean"]
].copy()

if since_launch.empty:
    raise ValueError("No delivered orders found since launch.")

last_date = since_launch["created_at_ist"].max().normalize()

calendar_dates = pd.date_range(
    start=LAUNCH_DATE,
    end=last_date,
    freq="D"
)

# Create every store-night, even when no order was placed.
store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"].unique(),
        calendar_dates
    ],
    names=["store_id", "night_date"]
).to_frame(index=False)

store_nights = store_nights.merge(
    night_stores[["store_id", "city"]],
    on="store_id",
    how="left"
)

store_nights["fixed_night_cost"] = night_store_cost

fixed_cost_by_city = (
    store_nights.groupby("city", as_index=False)
    .agg(fixed_night_cost=("fixed_night_cost", "sum"))
)

total_fixed_night_cost = store_nights["fixed_night_cost"].sum()

store_nights.to_csv(
    PROCESSED / "store_night_costs.csv",
    index=False
)

print("Night-enabled stores:", len(night_stores))
print("Calendar nights:", len(calendar_dates))
print("Total store-nights:", len(store_nights))
print("Total night fixed cost:", f"₹{total_fixed_night_cost:,.2f}")


# ============================================================
# 6. CITY AND TIME CONTRIBUTION MARGIN
# ============================================================

heading("6. CONTRIBUTION MARGIN BY CITY AND TIME")

margin_summary = (
    since_launch.groupby(
        ["city", "time_category"],
        as_index=False
    )
    .agg(
        delivered_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

margin_summary["packaging_cost"] = (
    margin_summary["delivered_orders"] * packaging_cost
)

# Add zero-order night rows for cities with enabled stores.
existing_night_cities = set(
    margin_summary.loc[
        margin_summary["time_category"] == "Night",
        "city"
    ]
)

missing_night_cities = fixed_cost_by_city[
    ~fixed_cost_by_city["city"].isin(existing_night_cities)
]["city"].tolist()

if missing_night_cities:
    extra_rows = pd.DataFrame({
        "city": missing_night_cities,
        "time_category": ["Night"] * len(missing_night_cities),
        "delivered_orders": [0] * len(missing_night_cities),
        "net_revenue": [0] * len(missing_night_cities),
        "rider_cost": [0] * len(missing_night_cities),
        "variable_contribution": [0] * len(missing_night_cities),
        "packaging_cost": [0] * len(missing_night_cities)
    })

    margin_summary = pd.concat(
        [margin_summary, extra_rows],
        ignore_index=True
    )

margin_summary = margin_summary.merge(
    fixed_cost_by_city,
    on="city",
    how="left"
)

margin_summary["fixed_night_cost"] = (
    margin_summary["fixed_night_cost"].fillna(0)
)

margin_summary["fixed_night_cost"] = margin_summary.apply(
    lambda row: (
        row["fixed_night_cost"]
        if row["time_category"] == "Night"
        else 0
    ),
    axis=1
)

margin_summary["total_contribution"] = (
    margin_summary["variable_contribution"]
    - margin_summary["fixed_night_cost"]
)

# Zero-order cities have no defined margin per order.
margin_summary["contribution_per_order"] = margin_summary.apply(
    lambda row: (
        row["total_contribution"] / row["delivered_orders"]
        if row["delivered_orders"] > 0
        else float("nan")
    ),
    axis=1
)

margin_summary.to_csv(
    PROCESSED / "contribution_margin_city_time.csv",
    index=False
)

show_table(
    margin_summary,
    "City and time contribution margin"
)

# Overall margin includes fixed costs for zero-order store nights.
overall_margin = (
    margin_summary.groupby("time_category", as_index=False)
    .agg(
        delivered_orders=("delivered_orders", "sum"),
        total_contribution=("total_contribution", "sum")
    )
)

overall_margin["contribution_per_order"] = (
    overall_margin["total_contribution"]
    / overall_margin["delivered_orders"]
)

show_table(overall_margin, "Overall night vs day margin")


# ============================================================
# 7. HOURLY CONTRIBUTION MARGIN
# ============================================================

hourly_margin = (
    since_launch.groupby(
        ["city", "order_hour"],
        as_index=False
    )
    .agg(
        delivered_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

hourly_margin["contribution_per_order_before_store_cost"] = (
    hourly_margin["variable_contribution"]
    / hourly_margin["delivered_orders"]
)

hourly_margin.to_csv(
    PROCESSED / "contribution_margin_by_hour.csv",
    index=False
)


# ============================================================
# 8. QUESTION 1 - DELIVERED ORDERS
# ============================================================

heading("8. ANSWERS TO 12 BUSINESS QUESTIONS")

q1 = len(delivered)

add_answer(
    1,
    "Delivered orders after cleaning",
    f"{q1:,}",
    "Unique delivered orders after deduplication and test-order removal."
)


# ============================================================
# QUESTION 2 - NET GMV BY CITY
# ============================================================

city_gmv = (
    since_launch.groupby("city", as_index=False)
    .agg(
        delivered_gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum")
    )
    .sort_values("net_gmv", ascending=False)
)

city_gmv.to_csv(
    PROCESSED / "net_gmv_by_city.csv",
    index=False
)

q2 = "; ".join(
    f"{row.city}: ₹{row.net_gmv:,.2f}"
    for row in city_gmv.itertuples()
)

add_answer(
    2,
    "Net GMV by city since launch",
    q2,
    "Delivered GMV plus linked negative refund GMV, grouped by original order city."
)


# ============================================================
# QUESTION 3 - NIGHT ORDER SHARE
# ============================================================

night_orders = since_launch[
    since_launch["time_category"] == "Night"
]

day_orders = since_launch[
    since_launch["time_category"] == "Day"
]

night_count = len(night_orders)
day_count = len(day_orders)
total_orders = night_count + day_count

night_share = (
    night_count / total_orders * 100
    if total_orders else 0
)

add_answer(
    3,
    "Night order share since launch",
    f"{night_share:.2f}% ({night_count:,}/{total_orders:,})",
    "Night delivered orders divided by all delivered orders since launch."
)


# ============================================================
# QUESTION 4 - AOV
# ============================================================

aov = since_launch.groupby("time_category")["gmv"].mean().to_dict()

night_aov = aov.get("Night", 0)
day_aov = aov.get("Day", 0)

add_answer(
    4,
    "AOV night vs day",
    f"Night: ₹{night_aov:,.2f}; Day: ₹{day_aov:,.2f}",
    "Average delivered order GMV grouped by night and day."
)


# ============================================================
# QUESTION 5 - ON TIME DELIVERY
# ============================================================

since_launch["is_on_time"] = (
    since_launch["delivered_minutes"]
    <= since_launch["promised_minutes"]
)

on_time = (
    since_launch.groupby("time_category")["is_on_time"]
    .mean()
    .mul(100)
    .to_dict()
)

night_ontime = on_time.get("Night", 0)
day_ontime = on_time.get("Day", 0)

add_answer(
    5,
    "On-time delivery percentage",
    f"Night: {night_ontime:.2f}%; Day: {day_ontime:.2f}%",
    "Delivered orders completed within promised minutes divided by delivered orders with timing data."
)


# ============================================================
# QUESTION 6 - CONTRIBUTION MARGIN PER ORDER
# ============================================================

margin_map = (
    overall_margin.set_index("time_category")[
        "contribution_per_order"
    ].to_dict()
)

night_margin = margin_map.get("Night", 0)
day_margin = margin_map.get("Day", 0)

add_answer(
    6,
    "Contribution margin per order",
    f"Night: ₹{night_margin:,.2f}; Day: ₹{day_margin:,.2f}",
    "Net revenue minus rider and packaging costs; night also includes fixed store-night costs."
)


# ============================================================
# QUESTION 7 - WORST NIGHT CITY
# ============================================================

night_city_margin = margin_summary[
    (margin_summary["time_category"] == "Night")
    & (margin_summary["delivered_orders"] > 0)
].sort_values("contribution_per_order")

if len(night_city_margin):
    worst = night_city_margin.iloc[0]
    q7 = (
        f"{worst['city']}: "
        f"₹{worst['contribution_per_order']:,.2f} per order"
    )
else:
    q7 = "No night orders found."

add_answer(
    7,
    "City with most negative night contribution margin per order",
    q7,
    "Lowest city-level night contribution per order after night fixed store costs."
)


# ============================================================
# QUESTION 8 - NIGHT REPEAT RATE
# ============================================================

night_customer_counts = (
    night_orders.groupby("customer_id")["order_id"].count()
)

night_customers = len(night_customer_counts)

repeat_customers = (
    night_customer_counts >= 2
).sum()

repeat_rate = (
    repeat_customers / night_customers * 100
    if night_customers else 0
)

add_answer(
    8,
    "Night repeat rate",
    f"{repeat_rate:.2f}% ({repeat_customers:,}/{night_customers:,})",
    "Night customers with at least two night orders divided by all night customers."
)


# ============================================================
# QUESTION 9 - REFUND RATE
# ============================================================

# Use ORIGINAL order timestamp and time category.
# Refund amount comes from the negative refund row's GMV.

refund_link_launch = refund_link[
    refund_link["created_at_ist_original"] >= LAUNCH_DATE
].copy()

refund_amount_by_time = (
    refund_link_launch.groupby("time_category_original")["gmv"]
    .sum()
    .abs()
    .to_dict()
)

gmv_by_time = (
    since_launch.groupby("time_category")["gmv"]
    .sum()
    .to_dict()
)

night_refund_rate = (
    refund_amount_by_time.get("Night", 0)
    / gmv_by_time.get("Night", 1)
    * 100
)

day_refund_rate = (
    refund_amount_by_time.get("Day", 0)
    / gmv_by_time.get("Day", 1)
    * 100
)

add_answer(
    9,
    "Refund rate night vs day",
    f"Night: {night_refund_rate:.2f}%; Day: {day_refund_rate:.2f}%",
    "Absolute linked refund GMV divided by original delivered GMV, grouped by original order time."
)


# ============================================================
# QUESTION 10 - DUPLICATES
# ============================================================

add_answer(
    10,
    "Duplicate order rows removed",
    f"{duplicate_rows_removed:,}",
    "Number of extra rows removed while keeping one row per unique order ID."
)


# ============================================================
# QUESTION 11 - UTC ROWS
# ============================================================

add_answer(
    11,
    "Raw rows with UTC timestamps",
    f"{utc_rows:,}",
    "Count of raw created_at timestamps ending in Z."
)


# ============================================================
# QUESTION 12 - EXPERIMENT
# ============================================================

assignment["experiment_group"] = (
    assignment["experiment_group"]
    .astype(str)
    .str.strip()
    .str.lower()
)

experiment_orders = since_launch.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

night_experiment_orders = experiment_orders[
    experiment_orders["time_category"] == "Night"
]

group_users = (
    assignment.groupby("experiment_group")["customer_id"].nunique()
)

group_night_orders = (
    night_experiment_orders.groupby("experiment_group")["order_id"].count()
)

free_users = int(group_users.get("free_delivery", 0))
control_users = int(group_users.get("control", 0))

free_orders = int(group_night_orders.get("free_delivery", 0))
control_orders = int(group_night_orders.get("control", 0))

free_per_user = free_orders / free_users if free_users else 0
control_per_user = control_orders / control_users if control_users else 0

lift = (
    (free_per_user / control_per_user - 1) * 100
    if control_per_user else 0
)

add_answer(
    12,
    "Night orders per assigned user",
    (
        f"Free delivery: {free_per_user:.4f}; "
        f"Control: {control_per_user:.4f}; "
        f"Lift: {lift:.2f}%"
    ),
    "Night orders divided by all assigned users in each group, including zero-order users."
)


# ============================================================
# SAVE 12 ANSWERS
# ============================================================

answers_df = pd.DataFrame(answers)

answers_df.to_csv(
    PROCESSED / "business_answers.csv",
    index=False
)

show_table(answers_df, "ALL 12 BUSINESS ANSWERS")


# ============================================================
# 9. EXPERIMENT ANALYSIS
# ============================================================

heading("9. EXPERIMENT ANALYSIS")

user_night_counts = (
    night_experiment_orders.groupby(
        ["customer_id", "experiment_group"]
    )["order_id"]
    .count()
    .reset_index(name="night_orders")
)

# Include users with zero night orders.
user_night_counts = assignment[
    ["customer_id", "experiment_group"]
].merge(
    user_night_counts,
    on=["customer_id", "experiment_group"],
    how="left"
)

user_night_counts["night_orders"] = (
    user_night_counts["night_orders"].fillna(0)
)

experiment_summary = (
    user_night_counts.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        users_with_night_orders=(
            "night_orders",
            lambda x: (x > 0).sum()
        ),
        total_night_orders=("night_orders", "sum"),
        average_night_orders_per_user=("night_orders", "mean"),
        variance_night_orders_per_user=("night_orders", "var")
    )
    .reset_index()
)

experiment_summary["night_conversion_pct"] = (
    experiment_summary["users_with_night_orders"]
    / experiment_summary["assigned_users"] * 100
)

experiment_order_metrics = (
    experiment_orders.groupby("experiment_group")
    .agg(
        average_order_gmv=("gmv", "mean"),
        average_variable_contribution=(
            "variable_contribution", "mean"
        )
    )
    .reset_index()
)

experiment_summary = experiment_summary.merge(
    experiment_order_metrics,
    on="experiment_group",
    how="left"
)

experiment_summary.to_csv(
    PROCESSED / "experiment_summary.csv",
    index=False
)

show_table(experiment_summary, "Experiment results")


# Difference in average night orders per assigned user.
free_row = experiment_summary[
    experiment_summary["experiment_group"] == "free_delivery"
]

control_row = experiment_summary[
    experiment_summary["experiment_group"] == "control"
]

if len(free_row) and len(control_row):
    f = free_row.iloc[0]
    c = control_row.iloc[0]

    n1 = int(f["assigned_users"])
    n0 = int(c["assigned_users"])

    mean1 = float(f["average_night_orders_per_user"])
    mean0 = float(c["average_night_orders_per_user"])

    var1 = float(f["variance_night_orders_per_user"])
    var0 = float(c["variance_night_orders_per_user"])

    se = math.sqrt(
        (var1 / n1 if n1 else 0)
        + (var0 / n0 if n0 else 0)
    )

    difference = mean1 - mean0

    if se > 0:
        z_score = difference / se
        p_value = math.erfc(abs(z_score) / math.sqrt(2))
        ci_low = difference - 1.96 * se
        ci_high = difference + 1.96 * se
    else:
        z_score = 0
        p_value = 1
        ci_low = difference
        ci_high = difference

    print("\nExperiment statistical comparison")
    print("Difference:", round(difference, 5))
    print("95% CI:", round(ci_low, 5), "to", round(ci_high, 5))
    print("Z-score:", round(z_score, 4))
    print("Approximate p-value:", round(p_value, 5))

    if p_value < 0.05:
        print("Statistically significant at 5% level.")
    else:
        print("Not statistically significant at 5% level.")


# Randomization check by city.
assignment_city = assignment.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

assignment_city["city"] = clean_city(assignment_city["city"])

randomization_city = (
    assignment_city.groupby(
        ["experiment_group", "city"]
    )["customer_id"]
    .nunique()
    .reset_index(name="assigned_users")
)

randomization_city.to_csv(
    PROCESSED / "experiment_randomization_city.csv",
    index=False
)

show_table(randomization_city, "Experiment city distribution")


# Weekly novelty check.
weekly = night_experiment_orders.copy()

weekly["week_start"] = (
    weekly["created_at_ist"]
    .dt.to_period("W")
    .dt.start_time
)

weekly_orders = (
    weekly.groupby(
        ["experiment_group", "week_start"]
    )["order_id"]
    .count()
    .reset_index(name="night_orders")
)

weekly_users = (
    assignment.groupby("experiment_group")["customer_id"]
    .nunique()
    .to_dict()
)

weekly_orders["assigned_users"] = (
    weekly_orders["experiment_group"].map(weekly_users)
)

weekly_orders["night_orders_per_assigned_user"] = (
    weekly_orders["night_orders"]
    / weekly_orders["assigned_users"]
)

weekly_orders.to_csv(
    PROCESSED / "experiment_weekly_novelty.csv",
    index=False
)

show_table(weekly_orders, "Weekly experiment trend")


# ============================================================
# 10. EXTRA ANALYSIS: DAYTIME ORDERS BY NIGHT CUSTOMERS
# ============================================================

heading("10. NIGHT CUSTOMERS ALSO ORDER DURING DAY?")

night_customer_ids = set(
    night_orders["customer_id"].unique()
)

night_customer_all_orders = since_launch[
    since_launch["customer_id"].isin(night_customer_ids)
]

day_orders_from_night_customers = night_customer_all_orders[
    night_customer_all_orders["time_category"] == "Day"
]

total_night_customers = len(night_customer_ids)

customers_also_ordering_day = (
    day_orders_from_night_customers["customer_id"].nunique()
)

day_customer_percentage = (
    customers_also_ordering_day / total_night_customers * 100
    if total_night_customers else 0
)

print(
    "Night customers who also ordered during day:",
    f"{customers_also_ordering_day:,}/{total_night_customers:,}"
)

print("Percentage:", f"{day_customer_percentage:.2f}%")


# ============================================================
# 11. DATA QUALITY REPORT
# ============================================================

heading("11. DATA QUALITY REPORT")

quality_report = pd.DataFrame([
    ["Raw order rows", raw_count],
    ["Duplicate rows removed", duplicate_rows_removed],
    ["Rows after deduplication", len(orders)],
    ["UTC timestamp rows", utc_rows],
    ["legacy_pos rows", legacy_rows],
    ["app rows", app_rows],
    ["City values corrected", city_rows_changed],
    ["Test orders excluded", test_count],
    ["Cancelled orders excluded", cancelled_count],
    ["Delivered orders after cleaning", len(delivered)],
    ["Refund rows after deduplication", len(refunds)],
    ["Linked refund rows", len(refund_link)]
], columns=["Data Quality Check", "Count"])

quality_report.to_csv(
    PROCESSED / "data_quality_report.csv",
    index=False
)

show_table(quality_report, "Data quality report")


# ============================================================
# 12. FINAL OUTPUT
# ============================================================

heading("12. PROJECT COMPLETED")

print("All reports saved inside:")
print(PROCESSED)

print("\nGenerated CSV files:")

for file in sorted(PROCESSED.glob("*.csv")):
    print("-", file.name)

print("\nZIPPTO BUSINESS ANALYSIS COMPLETED SUCCESSFULLY!")
