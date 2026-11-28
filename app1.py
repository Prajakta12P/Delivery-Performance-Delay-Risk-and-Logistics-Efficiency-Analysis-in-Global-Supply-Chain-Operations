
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

df.columns = df.columns.astype(str).str.strip()

# Remove accidental duplicate spaces
df.columns = df.columns.str.replace(r"\s+", " ", regex=True)

# Display actual column names for verification
with st.expander("View Dataset Column Names"):
    st.write(df.columns.tolist())

# ==========================================
# 4. IDENTIFY REQUIRED COLUMNS
# ==========================================

# Normalize column names for matching
def normalize_column(name):
    return "".join(
        ch.lower() for ch in name
        if ch.isalnum()
    )


column_lookup = {
    normalize_column(col): col
    for col in df.columns
}


def find_column(possible_names):

    for name in possible_names:

        key = normalize_column(name)

        if key in column_lookup:
            return column_lookup[key]

    return None


real_days_col = find_column([
    "Days for shipping (real)"
])

scheduled_days_col = find_column([
    "Days for shipment (scheduled)"
])

date_col = find_column([
    "order date (DateOrders)",
    "Order Date (DateOrders)",
    "order date",
    "Order Date"
])

shipping_col = find_column(["Shipping Mode"])
market_col = find_column(["Market"])
region_col = find_column(["Order Region"])
segment_col = find_column(["Customer Segment"])
risk_col = find_column(["Late_delivery_risk"])
country_col = find_column(["Order Country"])

required_columns = {
    "Actual shipping days": real_days_col,
    "Scheduled shipping days": scheduled_days_col,
    "Order date": date_col,
    "Shipping Mode": shipping_col,
    "Market": market_col,
    "Order Region": region_col,
    "Customer Segment": segment_col,
    "Late Delivery Risk": risk_col,
    "Order Country": country_col
}

missing = [
    name for name, col in required_columns.items()
    if col is None
]

if missing:
    st.error("Some required dataset columns are missing:")
    st.write(missing)
    st.write("Actual columns available:", df.columns.tolist())
    st.stop()


# ==========================================
# 5. DATA PREPROCESSING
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
    st.error("No valid order dates found in the dataset.")
    st.stop()


# ==========================================
# 6. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🔍 Dashboard Filters")

shipping_options = sorted(
    df[shipping_col].dropna().unique().tolist()
)

market_options = sorted(
    df[market_col].dropna().unique().tolist()
)

region_options = sorted(
    df[region_col].dropna().unique().tolist()
)

segment_options = sorted(
    df[segment_col].dropna().unique().tolist()
)

shipping_mode = st.sidebar.multiselect(
    "Select Shipping Mode",
    shipping_options,
    default=shipping_options
)

market = st.sidebar.multiselect(
    "Select Market",
    market_options,
    default=market_options
)

region = st.sidebar.multiselect(
    "Select Order Region",
    region_options,
    default=region_options
)

customer_segment = st.sidebar.multiselect(
    "Select Customer Segment",
    segment_options,
    default=segment_options
)


# ==========================================
# 7. DATE FILTER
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
# 8. APPLY ALL FILTERS
# ==========================================

filtered_df = df[
    df[shipping_col].isin(shipping_mode) &
    df[market_col].isin(market) &
    df[region_col].isin(region) &
    df[segment_col].isin(customer_segment)
].copy()


if len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = filtered_df[
        (filtered_df[date_col].dt.date >= start_date) &
        (filtered_df[date_col].dt.date <= end_date)
    ].copy()


st.subheader("Filtered Dataset")

st.write("Total Records:", len(filtered_df))

if filtered_df.empty:

    st.warning("No records found. Please change your filters.")
    st.stop()


# ==========================================
# 9. KEY PERFORMANCE INDICATORS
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

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Orders", total_orders)

col2.metric(
    "On-Time Delivery %",
    f"{(on_time / total_orders) * 100:.2f}%"
)

col3.metric("Late Deliveries", late)

col4.metric("Average Delivery Gap", f"{avg_delay:.2f} Days")

st.divider()


# ==========================================
# 10. DELIVERY STATUS ANALYSIS
# ==========================================

st.subheader("On-Time vs Late Delivery")

status = filtered_df["Delivery Category"].value_counts()

fig, ax = plt.subplots(figsize=(6, 4))

ax.bar(status.index, status.values, color="steelblue")

ax.set_title("Delivery Category")
ax.set_xlabel("Delivery Status")
ax.set_ylabel("Orders")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 11. LATE DELIVERY RISK
# ==========================================

st.subheader("Late Delivery Risk Distribution")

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
# 12. DELIVERY GAP DISTRIBUTION
# ==========================================

st.subheader("Delivery Gap Distribution")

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
# 13. DELAY SCORECARD
# ==========================================

st.subheader("Average Delay Scorecard")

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
    f"{filtered_df['Delivery Gap'].mean():.2f} Days"
)


# ==========================================
# 14. SHIPPING MODE COMPARISON
# ==========================================

st.header("🚚 Shipping Mode Comparison")

shipping_delay = (
    filtered_df.groupby(shipping_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

shipping_delay.plot(kind="bar", ax=ax, color="steelblue")

ax.set_title("Average Delivery Gap by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 15. SLA COMPLIANCE
# ==========================================

st.subheader("SLA Compliance by Shipping Mode")

sla = (
    filtered_df.groupby(shipping_col)[risk_col]
    .mean() * 100
).sort_values()

fig, ax = plt.subplots(figsize=(8, 5))

sla.plot(kind="bar", color="green", ax=ax)

ax.set_title("Late Delivery Risk (%) by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Late Delivery Risk (%)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 16. DELIVERY STATUS BY SHIPPING MODE
# ==========================================

st.subheader("Delivery Status by Shipping Mode")

status = pd.crosstab(
    filtered_df[shipping_col],
    filtered_df["Delivery Category"]
)

fig, ax = plt.subplots(figsize=(9, 6))

status.plot(kind="bar", stacked=True, ax=ax)

ax.set_title("Delivery Status by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Orders")
ax.legend(title="Delivery Category")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 17. REGIONAL ANALYSIS
# ==========================================

st.header("🌍 Regional & Market Analysis")

region_delay = (
    filtered_df.groupby(region_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(12, 6))

region_delay.plot(kind="bar", ax=ax, color="steelblue")

ax.set_title("Average Delivery Gap by Order Region")
ax.set_xlabel("Order Region")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 18. MARKET ANALYSIS
# ==========================================

market_delay = (
    filtered_df.groupby(market_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

market_delay.plot(kind="bar", color="orange", ax=ax)

ax.set_title("Market-wise Logistics Efficiency")
ax.set_xlabel("Market")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 19. TOP 10 COUNTRIES WITH HIGHEST DELAY
# ==========================================

st.subheader("Top 10 Countries with Highest Delay")

country_delay = (
    filtered_df.groupby(country_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
    .head(10)
)

fig, ax = plt.subplots(figsize=(10, 5))

country_delay.plot(kind="bar", color="red", ax=ax)

ax.set_title("Top 10 High Delay Countries")
ax.set_xlabel("Country")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 20. MARKET VS SHIPPING MODE HEATMAP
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
ax.set_xticklabels(heatmap.columns, rotation=45)

ax.set_yticks(range(len(heatmap.index)))
ax.set_yticklabels(heatmap.index)

plt.colorbar(im, ax=ax, label="Average Delivery Gap")

ax.set_title("Average Delivery Gap Heatmap")

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 21. CUSTOMER SEGMENT ANALYSIS
# ==========================================

st.subheader("Customer Segment-wise Delivery Performance")

customer_delay = (
    filtered_df.groupby(segment_col)["Delivery Gap"]
    .mean()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(figsize=(8, 5))

customer_delay.plot(kind="bar", color="purple", ax=ax)

ax.set_title("Average Delivery Gap by Customer Segment")
ax.set_xlabel("Customer Segment")
ax.set_ylabel("Average Delivery Gap (Days)")
ax.grid(axis="y", linestyle="--", alpha=0.5)

st.pyplot(fig)
plt.close(fig)


# ==========================================
# 22. FILTERED DATA TABLE
# ==========================================

st.header("📋 Filtered Order Details")

st.dataframe(
    filtered_df,
    use_container_width=True
)

st.success("Dashboard loaded successfully!")
