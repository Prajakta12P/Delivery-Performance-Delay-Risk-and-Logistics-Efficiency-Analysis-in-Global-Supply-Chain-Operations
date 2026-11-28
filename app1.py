
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import requests
import zipfile
import io

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Delivery Performance Dashboard",
    page_icon="🚚",
    layout="wide"
)

st.title("🚚 Delivery Performance Dashboard")
st.markdown("### Global Supply Chain Delivery Performance & Logistics Efficiency")


# ==========================================
# 2. LOAD DATASET FROM GITHUB ZIP
# ==========================================

@st.cache_data
def load_data():

    zip_url = "https://raw.githubusercontent.com/Prajakta12P/Delivery-Performance-Delay-Risk-and-Logistics-Efficiency-Analysis-in-Global-Supply-Chain-Operations/main/APL_Logistics12.zip"

    response = requests.get(zip_url, timeout=60)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content), "r") as zip_ref:

        csv_files = [
            name for name in zip_ref.namelist()
            if name.lower().endswith(".csv")
        ]

        if not csv_files:
            raise ValueError("No CSV file found inside ZIP!")

        with zip_ref.open(csv_files[0]) as file:
            data = pd.read_csv(file, encoding="latin1")

    return data


try:
    df = load_data()

except Exception as e:
    st.error(f"Dataset loading error: {e}")
    st.stop()


# ==========================================
# 3. CLEAN COLUMN NAMES
# ==========================================

df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.replace(r"\s+", " ", regex=True)
)


# Identify columns regardless of case or punctuation
def normalize_column(name):
    return "".join(
        char.lower() for char in str(name)
        if char.isalnum()
    )


column_lookup = {
    normalize_column(col): col
    for col in df.columns
}


def find_column(name):

    return column_lookup.get(normalize_column(name))


# Find actual dataset columns
real_days_col = find_column("Days for shipping (real)")
scheduled_days_col = find_column("Days for shipment (scheduled)")
date_col = find_column("order date (DateOrders)")
shipping_col = find_column("Shipping Mode")
market_col = find_column("Market")
region_col = find_column("Order Region")
segment_col = find_column("Customer Segment")
risk_col = find_column("Late_delivery_risk")
country_col = find_column("Order Country")


# Validate columns
required_columns = {
    "Days for shipping (real)": real_days_col,
    "Days for shipment (scheduled)": scheduled_days_col,
    "Order date (DateOrders)": date_col,
    "Shipping Mode": shipping_col,
    "Market": market_col,
    "Order Region": region_col,
    "Customer Segment": segment_col,
    "Late_delivery_risk": risk_col,
    "Order Country": country_col
}

missing_columns = [
    name for name, actual in required_columns.items()
    if actual is None
]

if missing_columns:
    st.error("Required columns are missing:")
    st.write(missing_columns)
    st.write("Available columns:", df.columns.tolist())
    st.stop()


# ==========================================
# 4. DATA PREPROCESSING
# ==========================================

df[date_col] = pd.to_datetime(
    df[date_col],
    errors="coerce"
)

df[real_days_col] = pd.to_numeric(
    df[real_days_col],
    errors="coerce"
)

df[scheduled_days_col] = pd.to_numeric(
    df[scheduled_days_col],
    errors="coerce"
)

df[risk_col] = pd.to_numeric(
    df[risk_col],
    errors="coerce"
)

df["Delivery Gap"] = (
    df[real_days_col] - df[scheduled_days_col]
)


def delivery_status(gap):

    if pd.isna(gap):
        return "Unknown"

    elif gap < 0:
        return "Early"

    elif gap == 0:
        return "On-time"

    else:
        return "Delayed"


df["Delivery Category"] = df["Delivery Gap"].apply(
    delivery_status
)

df = df.dropna(subset=[date_col])

if df.empty:
    st.error("No valid date records found.")
    st.stop()


# ==========================================
# 5. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🔍 Dashboard Filters")

# Shipping Mode Filter
shipping_mode = st.sidebar.multiselect(
    "Select Shipping Mode",
    options=sorted(df[shipping_col].dropna().unique()),
    default=sorted(df[shipping_col].dropna().unique())
)

# Market Filter
market = st.sidebar.multiselect(
    "Select Market",
    options=sorted(df[market_col].dropna().unique()),
    default=sorted(df[market_col].dropna().unique())
)

# Order Region Filter
region = st.sidebar.multiselect(
    "Select Order Region",
    options=sorted(df[region_col].dropna().unique()),
    default=sorted(df[region_col].dropna().unique())
)

# Customer Segment Filter
customer_segment = st.sidebar.multiselect(
    "Select Customer Segment",
    options=sorted(df[segment_col].dropna().unique()),
    default=sorted(df[segment_col].dropna().unique())
)


# ==========================================
# 6. DATE SELECTOR
# ==========================================

min_date = df[date_col].min().date()
max_date = df[date_col].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)


# ==========================================
# 7. APPLY ALL FILTERS
# ==========================================

filtered_df = df[
    (df[shipping_col].isin(shipping_mode)) &
    (df[market_col].isin(market)) &
    (df[region_col].isin(region)) &
    (df[segment_col].isin(customer_segment))
].copy()


# Date filtering
if len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = filtered_df[
        (filtered_df[date_col].dt.date >= start_date) &
        (filtered_df[date_col].dt.date <= end_date)
    ].copy()
# DEBUG: CHECK DASHBOARD EXECUTION

st.success("Dataset loaded successfully!")

st.write("Total filtered records:", len(filtered_df))

st.header("📊 DASHBOARD STARTED")

st.write("KPI section reached")

if filtered_df.empty:
    st.warning("No data available. Change your filters.")
    st.stop()

st.sidebar.divider()
st.sidebar.info(
    f"Filtered Orders: {len(filtered_df):,}"
)

if filtered_df.empty:
    st.warning("No data available for selected filters. Please change your filters.")
    st.stop()


# ==========================================
# 8. KEY PERFORMANCE INDICATORS
# ==========================================

st.header("📊 Key Performance Indicators")

total_orders = len(filtered_df)

on_time = (
    filtered_df["Delivery Category"] == "On-time"
).sum()

late = (
    filtered_df["Delivery Category"] == "Delayed"
).sum()

avg_delay = filtered_df["Delivery Gap"].mean()

on_time_percentage = (
    on_time / total_orders
) * 100

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Orders",
    f"{total_orders:,}"
)

col2.metric(
    "On-Time Delivery %",
    f"{on_time_percentage:.2f}%"
)

col3.metric(
    "Late Deliveries",
    f"{late:,}"
)

col4.metric(
    "Average Delivery Gap",
    f"{avg_delay:.2f} Days"
)

st.divider()


# ==========================================
# 9. DELIVERY STATUS ANALYSIS
# ==========================================

st.subheader("Delivery Performance Test Chart")

status = filtered_df["Delivery Category"].value_counts()

fig, ax = plt.subplots(figsize=(8, 5))

ax.bar(status.index, status.values, color="skyblue")

ax.set_title("Delivery Performance")
ax.set_xlabel("Delivery Status")
ax.set_ylabel("Number of Orders")

st.pyplot(fig)

plt.close(fig)

st.subheader("📦 On-Time vs Late Delivery")

status = filtered_df["Delivery Category"].value_counts()

fig, ax = plt.subplots(figsize=(6, 4))

ax.bar(
    status.index,
    status.values,
    color=["steelblue", "orange", "green", "gray"][:len(status)]
)

ax.set_title("Delivery Category")
ax.set_xlabel("Delivery Status")
ax.set_ylabel("Orders")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 10. LATE DELIVERY RISK DISTRIBUTION
# ==========================================

st.subheader("⚠️ Late Delivery Risk Distribution")

risk = filtered_df[risk_col].value_counts().sort_index()

if not risk.empty:

    labels = [
        "No Risk" if x == 0
        else "Late Risk" if x == 1
        else str(x)
        for x in risk.index
    ]

    fig, ax = plt.subplots(figsize=(5, 5))

    ax.pie(
        risk.values,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90
    )

    ax.set_title("Late Delivery Risk")

    st.pyplot(fig)
    plt.close(fig)


# ==========================================
# 11. DELIVERY GAP DISTRIBUTION
# ==========================================

st.subheader("📈 Delivery Gap Distribution")

fig, ax = plt.subplots(figsize=(8, 5))

ax.hist(
    filtered_df["Delivery Gap"].dropna(),
    bins=20,
    color="skyblue",
    edgecolor="black"
)

ax.set_title("Delivery Gap Histogram")
ax.set_xlabel("Delivery Gap (Days)")
ax.set_ylabel("Frequency")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 12. AVERAGE DELAY SCORECARD
# ==========================================

st.subheader("📋 Average Delay Scorecard")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Maximum Delay",
    f"{filtered_df['Delivery Gap'].max():.2f} Days"
)

col2.metric(
    "Minimum Delivery Gap",
    f"{filtered_df['Delivery Gap'].min():.2f} Days"
)

col3.metric(
    "Average Delivery Gap",
    f"{avg_delay:.2f} Days"
)


# ==========================================
# 13. SHIPPING MODE COMPARISON
# ==========================================

st.header("🚚 Shipping Mode Comparison")

shipping_delay = (
    filtered_df.groupby(shipping_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

shipping_delay.plot(
    kind="bar",
    ax=ax,
    color="steelblue"
)

ax.set_title("Average Delivery Gap by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 14. SLA COMPLIANCE BY SHIPPING MODE
# ==========================================

st.subheader("SLA Compliance by Shipping Mode")

sla = (
    filtered_df.groupby(shipping_col)[risk_col]
    .mean() * 100
).sort_values()

fig, ax = plt.subplots(figsize=(8, 5))

sla.plot(
    kind="bar",
    color="green",
    ax=ax
)

ax.set_title("Late Delivery Risk (%) by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Late Delivery Risk (%)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 15. DELIVERY STATUS BY SHIPPING MODE
# ==========================================

st.subheader("Delivery Status by Shipping Mode")

status = pd.crosstab(
    filtered_df[shipping_col],
    filtered_df["Delivery Category"]
)

fig, ax = plt.subplots(figsize=(9, 6))

status.plot(
    kind="bar",
    stacked=True,
    ax=ax
)

ax.set_title("Delivery Status by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Orders")
ax.legend(title="Delivery Category")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 16. REGIONAL ANALYSIS
# ==========================================

st.header("🌍 Regional & Market Analysis")

region_delay = (
    filtered_df.groupby(region_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(12, 6))

region_delay.plot(
    kind="bar",
    ax=ax,
    color="steelblue"
)

ax.set_title("Average Delivery Gap by Order Region")
ax.set_xlabel("Order Region")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 17. MARKET-WISE LOGISTICS EFFICIENCY
# ==========================================

market_delay = (
    filtered_df.groupby(market_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

market_delay.plot(
    kind="bar",
    color="orange",
    ax=ax
)

ax.set_title("Market-wise Logistics Efficiency")
ax.set_xlabel("Market")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 18. TOP 10 COUNTRIES WITH HIGHEST DELAY
# ==========================================

st.subheader("Top 10 Countries with Highest Delay")

country_delay = (
    filtered_df.groupby(country_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
    .head(10)
)

fig, ax = plt.subplots(figsize=(10, 5))

country_delay.plot(
    kind="bar",
    color="red",
    ax=ax
)

ax.set_title("Top 10 High Delay Countries")
ax.set_xlabel("Country")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 19. MARKET VS SHIPPING MODE HEATMAP
# ==========================================

st.subheader("Market vs Shipping Mode Heatmap")

heatmap = pd.pivot_table(
    filtered_df,
    values="Delivery Gap",
    index=market_col,
    columns=shipping_col,
    aggfunc="mean"
)

fig, ax = plt.subplots(figsize=(8, 5))

im = ax.imshow(
    heatmap,
    aspect="auto",
    cmap="YlOrRd"
)

ax.set_xticks(range(len(heatmap.columns)))
ax.set_xticklabels(
    heatmap.columns,
    rotation=45
)

ax.set_yticks(range(len(heatmap.index)))
ax.set_yticklabels(heatmap.index)

plt.colorbar(
    im,
    ax=ax,
    label="Average Delivery Gap"
)

ax.set_title("Average Delivery Gap Heatmap")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 20. CUSTOMER SEGMENT ANALYSIS
# ==========================================

st.subheader("Customer Segment-wise Delivery Performance")

customer_delay = (
    filtered_df.groupby(segment_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

customer_delay.plot(
    kind="bar",
    color="purple",
    ax=ax
)

ax.set_title("Average Delivery Gap by Customer Segment")
ax.set_xlabel("Customer Segment")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 21. FILTERED DATASET
# ==========================================

st.header("📋 Filtered Order Details")

st.write(
    f"Showing {len(filtered_df):,} records"
)

st.dataframe(
    filtered_df,
    use_container_width=True
)


# ==========================================
# 22. DOWNLOAD FILTERED DATA
# ==========================================

csv_data = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Filtered Dataset",
    data=csv_data,
    file_name="filtered_delivery_data.csv",
    mime="text/csv"
)


# ==========================================
# END OF DASHBOARD
# ==========================================

st.success("Dashboard loaded successfully!")
