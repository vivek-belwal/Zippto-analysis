import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


# ============================================================
# PAGE CONFIGURATION & THEME STYLING
# ============================================================
st.set_page_config(
    page_title="Zippto Night Owl — Performance Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 1.8rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 100%;
    }
    section[data-testid="stSidebar"] {
        background-color: #F0F2F6;
        border-right: 1px solid #E2E8F0;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E6EAF0;
        border-radius: 10px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    div[data-testid="stMetricLabel"] > div {
        font-size: 0.84rem;
        font-weight: 600;
        color: #475569;
    }
    div[data-testid="stMetricValue"] > div {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0F172A;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: -8px;
        margin-bottom: 4px;
        padding-left: 2px;
        line-height: 1.3;
    }
    .card-box {
        background-color: #FFFFFF;
        border: 1px solid #E6EAF0;
        border-radius: 10px;
        padding: 14px 18px 8px 18px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        margin-bottom: 0.9rem;
    }
    .card-title-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
    }
    .card-title {
        font-size: 1.0rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0;
    }
    .lift-badge {
        background-color: #ECFDF5;
        color: #059669;
        border: 1px solid #A7F3D0;
        border-radius: 999px;
        padding: 2px 10px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .lift-badge-neg {
        background-color: #FEF2F2;
        color: #DC2626;
        border: 1px solid #FECACA;
        border-radius: 999px;
        padding: 2px 10px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .status-pill {
        display: inline-block;
        background-color: #EEF2FF;
        color: #4338CA;
        border: 1px solid #C7D2FE;
        border-radius: 999px;
        padding: 4px 12px;
        font-size: 0.78rem;
        font-weight: 600;
        float: right;
        margin-top: 6px;
    }
    .pos-text { color: #059669; font-weight: 600; }
    .neg-text { color: #DC2626; font-weight: 600; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ============================================================
# CONSTANTS & HELPERS
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

LAUNCH_DATE = pd.Timestamp("2026-09-28")
FIRST_WEEK_START = pd.Timestamp("2026-08-03")

CITY_ORDER = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
HOUR_BAND_ORDER = [
    "Night (00–03)",
    "Morning (06–11)",
    "Afternoon (12–16)",
    "Evening (17–21)",
    "Late (22–23)",
]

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


def assign_hour_band(hour: int) -> str:
    if 0 <= hour <= 3:
        return "Night (00–03)"
    if 6 <= hour <= 11:
        return "Morning (06–11)"
    if 12 <= hour <= 16:
        return "Afternoon (12–16)"
    if 17 <= hour <= 21:
        return "Evening (17–21)"
    if 22 <= hour <= 23:
        return "Late (22–23)"
    return "Early (04–05)"


def format_inr_compact(val: float) -> str:
    sign = "−" if val < 0 else ""
    abs_v = abs(val)
    if abs_v >= 1e7:
        return f"{sign}₹{abs_v / 1e7:.2f} Cr"
    if abs_v >= 1e5:
        return f"{sign}₹{abs_v / 1e5:.2f} L"
    return f"{sign}₹{abs_v:,.0f}"


def format_inr_signed(val: float, decimals: int = 2) -> str:
    if pd.isna(val):
        return "—"
    if val < 0:
        return f"−₹{abs(val):,.{decimals}f}"
    return f"+₹{val:,.{decimals}f}"


def format_inr_plain(val: float, decimals: int = 2) -> str:
    if pd.isna(val):
        return "—"
    if val < 0:
        return f"−₹{abs(val):,.{decimals}f}"
    return f"₹{val:,.{decimals}f}"


# ============================================================
# CACHED DATA LOADER
# ============================================================
@st.cache_data(show_spinner="Loading Zippto Night Owl dataset...")
def load_dashboard_data():
    usecols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "order_hour",
        "time_category",
        "refund_gmv",
        "net_gmv",
    ]
    orders = pd.read_csv(
        PROCESSED_DIR / "delivered_orders_final.csv",
        usecols=usecols,
    )
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
    orders["order_date"] = orders["created_at_ist"].dt.normalize()
    orders["week_num"] = (
        (orders["created_at_ist"] - FIRST_WEEK_START).dt.days // 7
    ) + 1
    orders["week_start"] = FIRST_WEEK_START + pd.to_timedelta(
        (orders["week_num"] - 1) * 7, unit="D"
    )
    orders["week_short"] = "W" + orders["week_num"].astype(str)
    orders["week_label"] = (
        "W"
        + orders["week_num"].astype(str)
        + " ("
        + orders["week_start"].dt.strftime("%b %d")
        + ")"
    )
    orders["hour_band"] = orders["order_hour"].apply(assign_hour_band)
    orders["on_time"] = np.where(
        orders["delivered_minutes"].notna() & orders["promised_minutes"].notna(),
        orders["delivered_minutes"] <= orders["promised_minutes"],
        np.nan,
    )

    # Experiment assignment
    assignment = pd.read_csv(
        RAW_DIR / "experiment_assignment.csv",
        usecols=["customer_id", "experiment_group"],
    )
    orders = orders.merge(assignment, on="customer_id", how="left")
    orders["experiment_group"] = orders["experiment_group"].fillna("unassigned")

    # Cost model (matches analysis/business_analysis.py)
    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_cfg = json.load(f)
    gross_margin_rate = float(cost_cfg["gross_margin_on_goods"])
    packaging_cost = float(cost_cfg["packaging_cost_per_order"])
    night_store_cost = float(cost_cfg["night_store_cost_per_store_per_night_inr"])

    rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    rider_map = dict(
        zip(
            pd.to_numeric(rider_costs["hour"]),
            pd.to_numeric(rider_costs["rider_cost_per_order"]),
        )
    )
    orders["rider_cost"] = orders["order_hour"].map(rider_map).astype(float)
    orders["net_revenue"] = (
        gross_margin_rate
        * (orders["net_gmv"] - orders["discount"].fillna(0.0))
        + orders["delivery_fee"].fillna(0.0)
    )
    orders["variable_cost"] = orders["rider_cost"] + packaging_cost
    orders["variable_contribution"] = orders["net_revenue"] - orders["variable_cost"]

    # Stores & full calendar of night-store fixed costs (including zero-order store-nights)
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    stores["city"] = (
        stores["city"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
        .fillna(stores["city"].astype(str).str.strip().str.title())
    )
    stores["night_enabled_clean"] = (
        stores["night_enabled"].astype(str).str.strip().str.lower().isin(["true", "1", "yes"])
    )
    night_stores = stores[stores["night_enabled_clean"]].copy()

    max_date = orders["order_date"].max()
    cal_dates = pd.date_range(start=LAUNCH_DATE, end=max_date, freq="D")
    store_nights = pd.MultiIndex.from_product(
        [night_stores["store_id"].unique(), cal_dates],
        names=["store_id", "night_date"],
    ).to_frame(index=False)
    store_nights = store_nights.merge(
        night_stores[["store_id", "city"]], on="store_id", how="left"
    )
    store_nights["week_num"] = (
        (store_nights["night_date"] - FIRST_WEEK_START).dt.days // 7
    ) + 1
    store_nights["fixed_night_cost"] = night_store_cost

    # Customer-city mapping for experiment assigned user counts by city
    customers = pd.read_csv(RAW_DIR / "customers.csv", usecols=["customer_id", "city"])
    customers["city"] = (
        customers["city"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
        .fillna(customers["city"].astype(str).str.strip().str.title())
    )
    exp_users = assignment.merge(customers, on="customer_id", how="left")

    week_meta = (
        orders[["week_num", "week_short", "week_label", "week_start"]]
        .drop_duplicates()
        .sort_values("week_num")
        .reset_index(drop=True)
    )

    return orders, store_nights, exp_users, stores, week_meta


orders_df, store_nights_df, exp_users_df, stores_df, week_meta_df = load_dashboard_data()


# ============================================================
# MARGIN & FIXED NIGHT COST HELPER
# ============================================================
def compute_fixed_night_cost(
    df_slice: pd.DataFrame,
    selected_cities: list[str],
    selected_weeks: list[int],
    selected_bands: list[str],
    exp_group: str,
    full_orders: pd.DataFrame,
    group_by_cols: list[str] | None = None,
):
    """
    Compute fixed night store cost (₹2,300 / night-enabled store / calendar night >= W9).
    Applies only when 'Night (00–03)' is included and post-launch weeks are selected.
    When filtered to a single experiment group, allocates fixed night cost proportionally
    by that group's share of Night orders in the matching city/week scope.
    """
    post_launch_weeks = [w for w in selected_weeks if w >= 9]
    if "Night (00–03)" not in selected_bands or not post_launch_weeks:
        if group_by_cols is None:
            return 0.0
        return pd.DataFrame(columns=group_by_cols + ["fixed_night_cost"])

    sn = store_nights_df[
        store_nights_df["city"].isin(selected_cities)
        & store_nights_df["week_num"].isin(post_launch_weeks)
    ].copy()

    # Allocation ratio if filtered to a single experiment group
    alloc_ratio = 1.0
    if exp_group != "All":
        base_night = full_orders[
            (full_orders["time_category"] == "Night")
            & (full_orders["city"].isin(selected_cities))
            & (full_orders["week_num"].isin(post_launch_weeks))
        ]
        tot_n = len(base_night)
        grp_n = (base_night["experiment_group"] == exp_group).sum()
        alloc_ratio = (grp_n / tot_n) if tot_n > 0 else 0.0

    sn["fixed_night_cost"] = sn["fixed_night_cost"] * alloc_ratio

    if group_by_cols is None:
        return float(sn["fixed_night_cost"].sum())

    if "time_category" in group_by_cols:
        sn["time_category"] = "Night"
    if "hour_band" in group_by_cols:
        sn["hour_band"] = "Night (00–03)"

    valid_cols = [c for c in group_by_cols if c in sn.columns]
    if not valid_cols:
        return pd.DataFrame(columns=group_by_cols + ["fixed_night_cost"])

    grouped = sn.groupby(valid_cols, as_index=False)["fixed_night_cost"].sum()
    return grouped


# ============================================================
# SIDEBAR FILTERS
# ============================================================
ALL_CITIES = [c for c in CITY_ORDER if c in orders_df["city"].unique()]
ALL_BANDS = [b for b in HOUR_BAND_ORDER if b in orders_df["hour_band"].unique()]
WEEK_OPTIONS_ALL = week_meta_df["week_label"].tolist()
WEEK_OPTIONS_LAUNCH = week_meta_df.loc[week_meta_df["week_num"] >= 9, "week_label"].tolist()
LABEL_TO_WEEK_NUM = dict(zip(week_meta_df["week_label"], week_meta_df["week_num"]))


def reset_filters():
    for k in ["since_launch", "city_filter", "band_filter", "week_range", "exp_filter"]:
        st.session_state.pop(k, None)


def on_since_launch_change():
    labels = WEEK_OPTIONS_LAUNCH if st.session_state.get("since_launch", True) else WEEK_OPTIONS_ALL
    st.session_state["week_range"] = (labels[0], labels[-1])


with st.sidebar:
    st.markdown("### 🔽 Filters")

    since_launch_only = st.toggle(
        "Since Launch Only (W9–W16)",
        value=True if "since_launch" not in st.session_state else st.session_state["since_launch"],
        key="since_launch",
        on_change=on_since_launch_change,
    ) if "since_launch" not in st.session_state else st.toggle(
        "Since Launch Only (W9–W16)",
        key="since_launch",
        on_change=on_since_launch_change,
    )

    selected_cities = st.multiselect(
        "City",
        options=ALL_CITIES,
        default=ALL_CITIES if "city_filter" not in st.session_state else None,
        key="city_filter",
    ) if "city_filter" not in st.session_state else st.multiselect(
        "City",
        options=ALL_CITIES,
        key="city_filter",
    )

    selected_bands = st.multiselect(
        "Hour Band",
        options=ALL_BANDS,
        default=ALL_BANDS if "band_filter" not in st.session_state else None,
        key="band_filter",
    ) if "band_filter" not in st.session_state else st.multiselect(
        "Hour Band",
        options=ALL_BANDS,
        key="band_filter",
    )

    avail_week_labels = WEEK_OPTIONS_LAUNCH if since_launch_only else WEEK_OPTIONS_ALL
    raw_range = st.session_state.get("week_range")
    if (
        not isinstance(raw_range, (tuple, list))
        or len(raw_range) != 2
        or raw_range[0] not in avail_week_labels
        or raw_range[1] not in avail_week_labels
    ):
        if "week_range" in st.session_state:
            st.session_state["week_range"] = (avail_week_labels[0], avail_week_labels[-1])

    if "week_range" not in st.session_state:
        week_start_lbl, week_end_lbl = st.select_slider(
            "Week Range",
            options=avail_week_labels,
            value=(avail_week_labels[0], avail_week_labels[-1]),
            key="week_range",
        )
    else:
        week_start_lbl, week_end_lbl = st.select_slider(
            "Week Range",
            options=avail_week_labels,
            key="week_range",
        )
    if avail_week_labels.index(week_start_lbl) > avail_week_labels.index(week_end_lbl):
        week_start_lbl, week_end_lbl = week_end_lbl, week_start_lbl
    w_start = LABEL_TO_WEEK_NUM[week_start_lbl]
    w_end = LABEL_TO_WEEK_NUM[week_end_lbl]
    selected_weeks = list(range(w_start, w_end + 1))

    if "exp_filter" not in st.session_state:
        exp_group = st.radio(
            "Experiment Group",
            options=["All", "free_delivery", "control"],
            index=0,
            key="exp_filter",
        )
    else:
        exp_group = st.radio(
            "Experiment Group",
            options=["All", "free_delivery", "control"],
            key="exp_filter",
        )

    st.button("Reset Filters", on_click=reset_filters, width="content")

    st.divider()
    st.caption(
        "Data: Cleaned delivered orders · IST · Refunds netted · "
        "Fixed night store cost: ₹2,300/store-night"
    )

# Handle empty multiselect gracefully
if not selected_cities or not selected_bands:
    st.warning("Please select at least one **City** and one **Hour Band** in the sidebar.")
    st.stop()

# Filter primary dataset
filtered = orders_df[
    orders_df["city"].isin(selected_cities)
    & orders_df["hour_band"].isin(selected_bands)
    & orders_df["week_num"].isin(selected_weeks)
].copy()

if exp_group != "All":
    filtered = filtered[filtered["experiment_group"] == exp_group].copy()


# ============================================================
# HEADER
# ============================================================
hdr_left, hdr_right = st.columns([5, 1.4])
with hdr_left:
    st.markdown(
        "<h2 style='margin-bottom:2px; font-weight:750; color:#0F172A;'>"
        "Zippto Night Owl — Performance Dashboard</h2>",
        unsafe_allow_html=True,
    )
    city_txt = "All cities" if len(selected_cities) == len(ALL_CITIES) else ", ".join(selected_cities)
    exp_txt = "All experiment groups" if exp_group == "All" else f"Group: {exp_group}"
    launch_txt = "Since 28 Sep 2026 IST" if w_start >= 9 else "Includes pre-launch W1–W8"
    st.caption(
        f"Week {w_start}–{w_end} ({launch_txt}) · {len(filtered):,} delivered orders · {city_txt} · {exp_txt}"
    )
with hdr_right:
    st.markdown(
        "<div class='status-pill'>Live · Streamlit</div>",
        unsafe_allow_html=True,
    )

if filtered.empty:
    st.info("No delivered orders match the selected filters.")
    st.stop()


# ============================================================
# ROW 1 — 6 REQUIRED KPI METRIC CARDS
# ============================================================
total_orders = len(filtered)
night_df = filtered[filtered["time_category"] == "Night"]
day_df = filtered[filtered["time_category"] == "Day"]
night_orders_cnt = len(night_df)
day_orders_cnt = len(day_df)
night_share_pct = (night_orders_cnt / total_orders * 100) if total_orders else 0.0

gross_gmv = float(filtered["gmv"].sum())
net_gmv = float(filtered["net_gmv"].sum())
abs_refund = float(filtered["refund_gmv"].abs().sum())
refund_rate_pct = (abs_refund / gross_gmv * 100) if gross_gmv else 0.0

aov = float(filtered["gmv"].mean())
night_aov = float(night_df["gmv"].mean()) if night_orders_cnt else np.nan
day_aov = float(day_df["gmv"].mean()) if day_orders_cnt else np.nan

fixed_night_total = compute_fixed_night_cost(
    filtered, selected_cities, selected_weeks, selected_bands, exp_group, orders_df
)
total_var_contrib = float(filtered["variable_contribution"].sum())
total_contrib = total_var_contrib - fixed_night_total
margin_per_order = total_contrib / total_orders if total_orders else 0.0

night_margin_per_order = (
    (float(night_df["variable_contribution"].sum()) - fixed_night_total) / night_orders_cnt
    if night_orders_cnt
    else np.nan
)
day_margin_per_order = (
    float(day_df["variable_contribution"].sum()) / day_orders_cnt
    if day_orders_cnt
    else np.nan
)

cust_counts = filtered.groupby("customer_id").size()
repeat_rate = float((cust_counts >= 2).mean() * 100) if len(cust_counts) else 0.0
night_cust_counts = night_df.groupby("customer_id").size()
night_repeat_rate = (
    float((night_cust_counts >= 2).mean() * 100) if len(night_cust_counts) else np.nan
)

ot_valid = filtered["on_time"].dropna()
on_time_pct = float(ot_valid.mean() * 100) if len(ot_valid) else 0.0
night_ot_valid = night_df["on_time"].dropna()
day_ot_valid = day_df["on_time"].dropna()
night_ot_pct = float(night_ot_valid.mean() * 100) if len(night_ot_valid) else np.nan
day_ot_pct = float(day_ot_valid.mean() * 100) if len(day_ot_valid) else np.nan

k1, k2, k3, k4, k5, k6 = st.columns(6)

with k1:
    st.metric("Orders", f"{total_orders:,}")
    st.markdown(
        f"<div class='kpi-sub'>{night_share_pct:.1f}% Night ({night_orders_cnt:,})</div>",
        unsafe_allow_html=True,
    )

with k2:
    st.metric("Net GMV", format_inr_compact(net_gmv))
    st.markdown(
        f"<div class='kpi-sub'>−{refund_rate_pct:.2f}% refund rate</div>",
        unsafe_allow_html=True,
    )

with k3:
    st.metric("AOV", f"₹{aov:,.2f}")
    parts = []
    if not np.isnan(night_aov):
        parts.append(f"Night ₹{night_aov:,.0f}")
    if not np.isnan(day_aov):
        parts.append(f"Day ₹{day_aov:,.0f}")
    st.markdown(
        f"<div class='kpi-sub'>{' · '.join(parts)}</div>",
        unsafe_allow_html=True,
    )

with k4:
    st.metric("Margin / Order", format_inr_plain(margin_per_order))
    m_parts = []
    if not np.isnan(night_margin_per_order):
        cls = "neg-text" if night_margin_per_order < 0 else "pos-text"
        m_parts.append(f"Night <span class='{cls}'>{format_inr_plain(night_margin_per_order)}</span>")
    if not np.isnan(day_margin_per_order):
        cls = "neg-text" if day_margin_per_order < 0 else "pos-text"
        m_parts.append(f"Day <span class='{cls}'>{format_inr_plain(day_margin_per_order)}</span>")
    st.markdown(
        f"<div class='kpi-sub'>{' · '.join(m_parts)}</div>",
        unsafe_allow_html=True,
    )

with k5:
    st.metric("Repeat Rate", f"{repeat_rate:.2f}%")
    if not np.isnan(night_repeat_rate):
        st.markdown(
            f"<div class='kpi-sub'>Night: <span class='pos-text'>{night_repeat_rate:.2f}%</span></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div class='kpi-sub'>Day orders only</div>",
            unsafe_allow_html=True,
        )

with k6:
    st.metric("On-Time %", f"{on_time_pct:.2f}%")
    ot_parts = []
    if not np.isnan(night_ot_pct):
        ot_parts.append(f"Night {night_ot_pct:.1f}%")
    if not np.isnan(day_ot_pct):
        ot_parts.append(f"Day {day_ot_pct:.1f}%")
    st.markdown(
        f"<div class='kpi-sub'>{' · '.join(ot_parts)}</div>",
        unsafe_allow_html=True,
    )

if exp_group != "All" and "Night (00–03)" in selected_bands and any(w >= 9 for w in selected_weeks):
    st.caption(
        f"Note: Fixed night store costs are allocated proportionally to `{exp_group}` based on its Night order share in the selected cities/weeks."
    )


# ============================================================
# ROW 2 — MARGIN BY CITY & WEEKLY EXPERIMENT LIFT
# ============================================================
c_left, c_right = st.columns(2)

with c_left:
    with st.container(border=True):
        st.markdown(
            "<p class='card-title'>Contribution Margin / Order by City (Day vs Night)</p>",
            unsafe_allow_html=True,
        )

        city_time = (
            filtered.groupby(["city", "time_category"], as_index=False)
            .agg(
                orders=("order_id", "count"),
                variable_contribution=("variable_contribution", "sum"),
            )
        )
        fn_city_time = compute_fixed_night_cost(
            filtered,
            selected_cities,
            selected_weeks,
            selected_bands,
            exp_group,
            orders_df,
            group_by_cols=["city", "time_category"],
        )
        city_time = city_time.merge(
            fn_city_time, on=["city", "time_category"], how="left"
        )
        city_time["fixed_night_cost"] = city_time["fixed_night_cost"].fillna(0.0)
        city_time["total_contrib"] = (
            city_time["variable_contribution"] - city_time["fixed_night_cost"]
        )
        city_time["margin_per_order"] = city_time["total_contrib"] / city_time["orders"]

        fig_cm = go.Figure()
        cities_present = [c for c in CITY_ORDER if c in selected_cities]

        for t_cat, color in [("Day", "#0F766E"), ("Night", "#DC2626")]:
            sub = (
                city_time[city_time["time_category"] == t_cat]
                .set_index("city")
                .reindex(cities_present)
                .reset_index()
            )
            if sub["orders"].fillna(0).sum() == 0:
                continue
            bar_colors = (
                ["#DC2626" if (pd.notna(v) and v < 0) else "#4338CA" for v in sub["margin_per_order"]]
                if t_cat == "Night"
                else color
            )
            text_vals = [
                f"{'+' if v >= 0 else '−'}₹{abs(v):.1f}" if pd.notna(v) else ""
                for v in sub["margin_per_order"]
            ]
            fig_cm.add_trace(
                go.Bar(
                    name=t_cat,
                    x=sub["city"],
                    y=sub["margin_per_order"],
                    marker_color=bar_colors,
                    text=text_vals,
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "<b>%{x} · " + t_cat + "</b><br>"
                        "Margin/Order: ₹%{y:,.2f}<br>"
                        "<extra></extra>"
                    ),
                )
            )

        fig_cm.add_hline(y=0, line_dash="dash", line_color="#94A3B8", line_width=1.2)
        fig_cm.update_layout(
            barmode="group",
            height=280,
            margin=dict(l=10, r=10, t=28, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                title=None,
            ),
            yaxis=dict(
                title=None,
                tickprefix="₹",
                gridcolor="#EEF2F6",
                zeroline=False,
                range=[
                    min(-75, float(city_time["margin_per_order"].min()) - 22)
                    if not city_time.empty
                    else -75,
                    max(120, float(city_time["margin_per_order"].max()) + 24)
                    if not city_time.empty
                    else 120,
                ],
            ),
            xaxis=dict(title=None),
        )
        st.plotly_chart(fig_cm, width="stretch", config={"displayModeBar": False})

with c_right:
    with st.container(border=True):
        # Compute weekly novelty lift on post-launch night orders for selected cities & weeks
        post_weeks = [w for w in selected_weeks if w >= 9]
        exp_scope_users = exp_users_df[exp_users_df["city"].isin(selected_cities)]
        grp_denominators = (
            exp_scope_users.groupby("experiment_group")["customer_id"].nunique().to_dict()
        )

        exp_orders_scope = orders_df[
            (orders_df["time_category"] == "Night")
            & (orders_df["city"].isin(selected_cities))
            & (orders_df["week_num"].isin(post_weeks))
            & (orders_df["experiment_group"].isin(["free_delivery", "control"]))
        ]
        if exp_group != "All":
            exp_orders_scope = exp_orders_scope[
                exp_orders_scope["experiment_group"] == exp_group
            ]

        fd_tot = len(exp_orders_scope[exp_orders_scope["experiment_group"] == "free_delivery"])
        ct_tot = len(exp_orders_scope[exp_orders_scope["experiment_group"] == "control"])
        fd_u = grp_denominators.get("free_delivery", 0)
        ct_u = grp_denominators.get("control", 0)
        fd_rate = (fd_tot / fd_u) if fd_u else 0.0
        ct_rate = (ct_tot / ct_u) if ct_u else 0.0

        if exp_group == "All" and ct_rate > 0:
            lift_pct = (fd_rate / ct_rate - 1.0) * 100.0
            badge_cls = "lift-badge" if lift_pct >= 0 else "lift-badge-neg"
            badge_html = f"<span class='{badge_cls}'>{'+' if lift_pct >= 0 else ''}{lift_pct:.2f}% overall lift</span>"
        else:
            badge_html = f"<span class='lift-badge'>Group: {exp_group}</span>"

        st.markdown(
            "<div class='card-title-row'>"
            "<p class='card-title'>Weekly Experiment Lift: Night Orders / Assigned User</p>"
            f"{badge_html}</div>",
            unsafe_allow_html=True,
        )

        if not post_weeks or exp_orders_scope.empty:
            st.info("Select post-launch weeks (W9–W16) to view the Night free-delivery experiment trend.")
        else:
            wk_exp = (
                exp_orders_scope.groupby(["week_num", "week_short", "experiment_group"], as_index=False)
                .agg(night_orders=("order_id", "count"))
                .sort_values("week_num")
            )
            wk_exp["assigned_users"] = wk_exp["experiment_group"].map(grp_denominators)
            wk_exp["orders_per_user"] = wk_exp["night_orders"] / wk_exp["assigned_users"]

            fig_exp = go.Figure()
            for grp, color, dash, pos in [
                ("free_delivery", "#4338CA", "solid", "top center"),
                ("control", "#64748B", "dash", "bottom center"),
            ]:
                sub = wk_exp[wk_exp["experiment_group"] == grp].sort_values("week_num")
                if sub.empty:
                    continue
                fig_exp.add_trace(
                    go.Scatter(
                        name=grp,
                        x=sub["week_short"],
                        y=sub["orders_per_user"],
                        mode="lines+markers+text",
                        line=dict(color=color, width=2.6, dash=dash),
                        marker=dict(size=7, color=color),
                        text=[f"{v:.3f}" for v in sub["orders_per_user"]],
                        textposition=pos,
                        textfont=dict(size=10, color=color),
                        hovertemplate=(
                            f"<b>{grp}</b> (%{{x}})<br>"
                            "Night Orders / User: %{y:.4f}<br>"
                            "<extra></extra>"
                        ),
                    )
                )

            if exp_group == "All" and len(post_weeks) >= 4:
                fig_exp.add_annotation(
                    x=wk_exp["week_short"].iloc[min(3, len(wk_exp["week_short"].unique()) - 1)],
                    y=float(wk_exp["orders_per_user"].mean()),
                    text="Novelty decay",
                    showarrow=False,
                    font=dict(size=11, color="#64748B", style="italic"),
                    yshift=-8,
                )

            y_max = max(0.125, float(wk_exp["orders_per_user"].max()) + 0.018)
            y_min = max(0.0, float(wk_exp["orders_per_user"].min()) - 0.022)
            fig_exp.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=28, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1,
                    title=None,
                ),
                yaxis=dict(
                    title=None,
                    gridcolor="#EEF2F6",
                    range=[y_min, y_max],
                    tickformat=".3f",
                ),
                xaxis=dict(title=None),
            )
            st.plotly_chart(fig_exp, width="stretch", config={"displayModeBar": False})


# ============================================================
# ROW 3 — ORDERS & ON-TIME % BY HOUR BAND + NET GMV BY CITY
# ============================================================
c2_left, c2_right = st.columns(2)

with c2_left:
    with st.container(border=True):
        st.markdown(
            "<p class='card-title'>Orders & On-Time % by Hour Band</p>",
            unsafe_allow_html=True,
        )
        hb_df = (
            filtered.groupby("hour_band", as_index=False)
            .agg(
                orders=("order_id", "count"),
                on_time_pct=("on_time", lambda s: float(s.dropna().mean() * 100) if len(s.dropna()) else 0.0),
            )
        )
        hb_df["sort_idx"] = hb_df["hour_band"].apply(
            lambda x: HOUR_BAND_ORDER.index(x) if x in HOUR_BAND_ORDER else 99
        )
        hb_df = hb_df.sort_values("sort_idx")

        fig_hb = make_subplots(specs=[[{"secondary_y": True}]])
        bar_cols = [
            "#4338CA" if b == "Night (00–03)" else "#7BB0AC"
            for b in hb_df["hour_band"]
        ]
        fig_hb.add_trace(
            go.Bar(
                name="Orders",
                x=hb_df["hour_band"],
                y=hb_df["orders"],
                marker_color=bar_cols,
                text=[f"{o / 1000:.1f}k" for o in hb_df["orders"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="<b>%{x}</b><br>Orders: %{y:,}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig_hb.add_trace(
            go.Scatter(
                name="On-Time %",
                x=hb_df["hour_band"],
                y=hb_df["on_time_pct"],
                mode="lines+markers+text",
                line=dict(color="#475569", width=2.2),
                marker=dict(
                    size=8,
                    color=["#4338CA" if b == "Night (00–03)" else "#475569" for b in hb_df["hour_band"]],
                ),
                text=[f"{p:.1f}%" for p in hb_df["on_time_pct"]],
                textposition="top center",
                textfont=dict(
                    size=11,
                    color=["#4338CA" if b == "Night (00–03)" else "#334155" for b in hb_df["hour_band"]],
                ),
                hovertemplate="<b>%{x}</b><br>On-Time %: %{y:.2f}%<extra></extra>",
            ),
            secondary_y=True,
        )

        max_ord = float(hb_df["orders"].max()) if not hb_df.empty else 60000
        fig_hb.update_layout(
            height=265,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
        )
        fig_hb.update_yaxes(
            title_text="Orders",
            range=[0, max_ord * 1.28],
            gridcolor="#EEF2F6",
            secondary_y=False,
        )
        fig_hb.update_yaxes(
            title_text="On-Time %",
            range=[0, 108],
            ticksuffix="%",
            showgrid=False,
            secondary_y=True,
        )
        st.plotly_chart(fig_hb, width="stretch", config={"displayModeBar": False})

with c2_right:
    with st.container(border=True):
        st.markdown(
            f"<p class='card-title'>Net GMV Share by City (W{w_start}–W{w_end})</p>",
            unsafe_allow_html=True,
        )
        city_gmv = (
            filtered.groupby("city", as_index=False)
            .agg(net_gmv=("net_gmv", "sum"))
            .sort_values("net_gmv", ascending=True)
        )
        tot_gmv_slice = float(city_gmv["net_gmv"].sum())
        city_gmv["share_pct"] = np.where(
            tot_gmv_slice > 0, city_gmv["net_gmv"] / tot_gmv_slice * 100, 0.0
        )

        fig_city = go.Figure(
            go.Bar(
                y=city_gmv["city"],
                x=city_gmv["net_gmv"],
                orientation="h",
                marker=dict(
                    color=city_gmv["net_gmv"],
                    colorscale=[[0, "#509B9C"], [0.5, "#2E74A6"], [1, "#4338CA"]],
                    showscale=False,
                ),
                text=[
                    f"{format_inr_compact(g)} ({s:.1f}%)"
                    for g, s in zip(city_gmv["net_gmv"], city_gmv["share_pct"])
                ],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Net GMV: ₹%{x:,.2f}<extra></extra>",
            )
        )
        max_g = float(city_gmv["net_gmv"].max()) if not city_gmv.empty else 1.0
        fig_city.update_layout(
            height=265,
            margin=dict(l=10, r=20, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                showgrid=True,
                gridcolor="#EEF2F6",
                showticklabels=False,
                range=[0, max_g * 1.38],
            ),
            yaxis=dict(title=None),
        )
        st.plotly_chart(fig_city, width="stretch", config={"displayModeBar": False})


# ============================================================
# ROW 4 — INTERACTIVE DRILL-DOWN EXPLORER
# ============================================================
def summarize_drilldown(df_sub: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    if df_sub.empty:
        return pd.DataFrame()

    agg = (
        df_sub.groupby(group_cols, as_index=False)
        .agg(
            Orders=("order_id", "count"),
            **{
                "Net GMV": ("net_gmv", "sum"),
                "AOV": ("gmv", "mean"),
                "var_contrib": ("variable_contribution", "sum"),
                "Repeat %": (
                    "customer_id",
                    lambda s: float((s.value_counts() >= 2).mean() * 100) if len(s) else 0.0,
                ),
                "On-Time %": (
                    "on_time",
                    lambda s: float(s.dropna().mean() * 100) if len(s.dropna()) else 0.0,
                ),
            },
        )
    )

    fn = compute_fixed_night_cost(
        df_sub,
        selected_cities,
        selected_weeks,
        selected_bands,
        exp_group,
        orders_df,
        group_by_cols=group_cols,
    )
    if not fn.empty and all(c in fn.columns for c in group_cols):
        agg = agg.merge(fn, on=group_cols, how="left")
    else:
        agg["fixed_night_cost"] = 0.0

    # Fixed night cost applies only to Night rows when hour_band is in group_cols
    if "hour_band" in group_cols:
        agg.loc[agg["hour_band"] != "Night (00–03)", "fixed_night_cost"] = 0.0

    agg["fixed_night_cost"] = agg["fixed_night_cost"].fillna(0.0)
    agg["Margin / Order"] = (agg["var_contrib"] - agg["fixed_night_cost"]) / agg["Orders"]
    agg = agg.drop(columns=["var_contrib", "fixed_night_cost"])
    return agg


def style_drilldown_table(df_table: pd.DataFrame):
    def color_margin(val):
        if pd.isna(val):
            return ""
        if val < 0:
            return "color: #DC2626; font-weight: 600;"
        return "color: #059669; font-weight: 600;"

    fmt = {
        "Orders": "{:,.0f}",
        "Net GMV": lambda v: format_inr_compact(v),
        "AOV": "₹{:,.0f}",
        "Margin / Order": lambda v: format_inr_signed(v, 2),
        "Repeat %": "{:.1f}%",
        "On-Time %": "{:.1f}%",
    }
    return (
        df_table.style.format(fmt)
        .map(color_margin, subset=["Margin / Order"])
    )


def sort_drilldown(df_table: pd.DataFrame, sort_choice: str) -> pd.DataFrame:
    if df_table.empty:
        return df_table
    mapping = {
        "Margin / Order (Asc)": ("Margin / Order", True),
        "Margin / Order (Desc)": ("Margin / Order", False),
        "Orders (Desc)": ("Orders", False),
        "Net GMV (Desc)": ("Net GMV", False),
        "On-Time % (Desc)": ("On-Time %", False),
    }
    col, asc = mapping[sort_choice]
    return df_table.sort_values(col, ascending=asc).reset_index(drop=True)


with st.container(border=True):
    dd_head, dd_sort_col = st.columns([3.5, 1.3])
    with dd_head:
        st.markdown("<p class='card-title'>Drill-Down Explorer</p>", unsafe_allow_html=True)
    with dd_sort_col:
        sort_option = st.selectbox(
            "Sort",
            options=[
                "Margin / Order (Asc)",
                "Margin / Order (Desc)",
                "Orders (Desc)",
                "Net GMV (Desc)",
                "On-Time % (Desc)",
            ],
            label_visibility="collapsed",
        )

    tab_city, tab_band, tab_store, tab_orders = st.tabs(
        ["City", "Hour Band", "Store", "Order Sample"]
    )

    with tab_city:
        city_tbl = sort_drilldown(summarize_drilldown(filtered, ["city"]), sort_option)
        city_tbl = city_tbl.rename(columns={"city": "City"})
        st.dataframe(style_drilldown_table(city_tbl), width="stretch", hide_index=True)

    with tab_band:
        f_col1, f_col2 = st.columns([1.2, 3.8])
        with f_col1:
            dd_city_for_band = st.selectbox(
                "Drill into City",
                options=["All Cities"] + [c for c in CITY_ORDER if c in selected_cities],
                key="dd_city_band",
            )
        sub_band = (
            filtered
            if dd_city_for_band == "All Cities"
            else filtered[filtered["city"] == dd_city_for_band]
        )
        band_tbl = sort_drilldown(
            summarize_drilldown(sub_band, ["city", "hour_band"]), sort_option
        )
        band_tbl = band_tbl.rename(columns={"city": "City", "hour_band": "Hour Band"})
        st.dataframe(style_drilldown_table(band_tbl), width="stretch", hide_index=True)

    with tab_store:
        s_col1, s_col2, s_col3 = st.columns([1.2, 1.4, 2.4])
        with s_col1:
            dd_city_store = st.selectbox(
                "City",
                options=["All Cities"] + [c for c in CITY_ORDER if c in selected_cities],
                key="dd_city_store",
            )
        with s_col2:
            dd_band_store = st.selectbox(
                "Hour Band",
                options=["All Hour Bands"] + [b for b in HOUR_BAND_ORDER if b in selected_bands],
                key="dd_band_store",
            )
        with s_col3:
            st.caption(
                f"Path: {dd_city_store} → {dd_band_store} → Store Level "
                "(night-enabled store fixed costs included on Night rows)"
            )

        sub_store = filtered.copy()
        if dd_city_store != "All Cities":
            sub_store = sub_store[sub_store["city"] == dd_city_store]
        if dd_band_store != "All Hour Bands":
            sub_store = sub_store[sub_store["hour_band"] == dd_band_store]

        store_tbl = sort_drilldown(
            summarize_drilldown(sub_store, ["city", "store_id", "hour_band"]),
            sort_option,
        )
        store_tbl = store_tbl.rename(
            columns={"city": "City", "store_id": "Store ID", "hour_band": "Hour Band"}
        )
        st.dataframe(
            style_drilldown_table(store_tbl),
            width="stretch",
            hide_index=True,
            height=240,
        )

    with tab_orders:
        o_col1, o_col2 = st.columns([1.5, 3.5])
        avail_stores = sorted(filtered["store_id"].unique().tolist())
        with o_col1:
            dd_store_pick = st.selectbox(
                "Inspect Store Orders",
                options=["All Stores"] + avail_stores,
                key="dd_store_orders",
            )
        with o_col2:
            st.caption("Showing top 100 matching delivered orders (most recent IST timestamp first).")

        ord_sub = (
            filtered if dd_store_pick == "All Stores" else filtered[filtered["store_id"] == dd_store_pick]
        )
        ord_sample = (
            ord_sub.sort_values("created_at_ist", ascending=False)
            .head(100)[
                [
                    "order_id",
                    "created_at_ist",
                    "city",
                    "store_id",
                    "hour_band",
                    "experiment_group",
                    "gmv",
                    "net_gmv",
                    "variable_contribution",
                    "promised_minutes",
                    "delivered_minutes",
                    "on_time",
                ]
            ]
            .rename(
                columns={
                    "order_id": "Order ID",
                    "created_at_ist": "Timestamp (IST)",
                    "city": "City",
                    "store_id": "Store ID",
                    "hour_band": "Hour Band",
                    "experiment_group": "Exp Group",
                    "gmv": "GMV",
                    "net_gmv": "Net GMV",
                    "variable_contribution": "Var Margin",
                    "promised_minutes": "Promised (m)",
                    "delivered_minutes": "Delivered (m)",
                    "on_time": "On-Time",
                }
            )
        )
        st.dataframe(
            ord_sample.style.format(
                {
                    "GMV": "₹{:,.2f}",
                    "Net GMV": "₹{:,.2f}",
                    "Var Margin": lambda v: format_inr_signed(v, 2),
                    "Promised (m)": "{:.0f}",
                    "Delivered (m)": "{:.0f}",
                }
            ),
            width="stretch",
            hide_index=True,
            height=240,
        )
