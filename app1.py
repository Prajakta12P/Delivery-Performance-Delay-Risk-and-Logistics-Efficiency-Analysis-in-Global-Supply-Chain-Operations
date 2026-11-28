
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

        # Find CSV file inside ZIP
        csv_files = [
            name for name in zip_ref.namelist()
            if name.lower().endswith(".csv")
        ]

        if not csv_files:
            raise ValueError("No CSV file found inside ZIP!")

        st.write("Dataset file:", csv_files[0])

        with zip_ref.open(csv_files[0]) as file:
            data = pd.read_csv(file, encoding="latin1")

    return data


try:
    df = load_data()
except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()


# ==========================================
# 3. DATA PREPROCESSING
# ==========================================

df["Delivery Gap"] = (
    df["Days for shipping (real)"]
    - df["Days for shipment (scheduled)"]
)

def delivery_status(gap):

    if gap < 0:
        return "Early"
    elif gap == 0:
        return "On-time"
    else:
        return "Delayed"


df["Delivery Category"] = df["Delivery Gap"].apply(delivery_status)

df["order date (DateOrders)"] = pd.to_datetime(
    df["order date (DateOrders)"],
    errors="coerce"
)

# ==========================================
# 4. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🔍 Dashboard Filters")

shipping_mode = st.sidebar.multiselect(
    "Select Shipping Mode",
    options=sorted(df["Shipping Mode"].dropna().unique()),
    default=sorted(df["Shipping Mode"].dropna().unique())
)

market = st.sidebar.multiselect(
    "Select Market",
    options=sorted(df["Market"].dropna().unique()),
    default=sorted(df["Market"].dropna().unique())
)

region = st.sidebar.multiselect(
    "Select Order Region",
    options=sorted(df["Order Region"].dropna().unique()),
    default=sorted(df["Order Region"].dropna().unique())
)

customer_segment = st.sidebar.multiselect(
    "Select Customer Segment",
    options=sorted(df["Customer Segment"].dropna().unique()),
    default=sorted(df["Customer Segment"].dropna().unique())
)

# Date selector

min_date = df["order date (DateOrders)"].min().date()
max_date = df["order date (DateOrders)"].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# ==========================================
# 5. APPLY ALL FILTERS
# ==========================================

filtered_df = df[
    (df["Shipping Mode"].isin(shipping_mode)) &
    (df["Market"].isin(market)) &
    (df["Order Region"].isin(region)) &
    (df["Customer Segment"].isin(customer_segment))
].copy()

# Apply date filter only when both dates are selected

if len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = filtered_df[
        (filtered_df["order date (DateOrders)"].dt.date >= start_date) &
        (filtered_df["order date (DateOrders)"].dt.date <= end_date)
    ]

st.subheader("Filtered Dataset")

st.write("Total Records:", len(filtered_df))

if filtered_df.empty:
    st.warning("No data available for the selected filters.")
    st.stop()

# ==========================================
# 6. KEY PERFORMANCE INDICATORS
# ==========================================

st.header("📊 Key Performance Indicators")

total_orders = len(filtered_df)

on_time = len(
    filtered_df[filtered_df["Delivery Category"] == "On-time"]
)

late = len(
    filtered_df[filtered_df["Delivery Category"] == "Delayed"]
)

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
# 7. DELIVERY STATUS ANALYSIS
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
# 8. LATE DELIVERY RISK DISTRIBUTION
# ==========================================

st.subheader("Late Delivery Risk Distribution")

risk = filtered_df["Late_delivery_risk"].value_counts().sort_index()

risk_labels = {
    0: "No Risk",
    1: "Late Risk"
}

labels = [risk_labels.get(x, str(x)) for x in risk.index]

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
# 9. DELIVERY GAP DISTRIBUTION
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
# 10. DELAY SCORECARD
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
# 11. SHIPPING MODE COMPARISON
# ==========================================

st.header("🚚 Shipping Mode Comparison")

shipping_delay = (
    filtered_df.groupby("Shipping Mode")["Delivery Gap"]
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
# 12. SLA COMPLIANCE BY SHIPPING MODE
# ==========================================

st.subheader("SLA Compliance by Shipping Mode")

sla = (
    filtered_df.groupby("Shipping Mode")["Late_delivery_risk"]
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
# 13. DELIVERY STATUS BY SHIPPING MODE
# ==========================================

st.subheader("Delivery Status by Shipping Mode")

status = pd.crosstab(
    filtered_df["Shipping Mode"],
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
# 14. REGIONAL ANALYSIS
# ==========================================

st.header("🌍 Regional & Market Analysis")

region_delay = (
    filtered_df.groupby("Order Region")["Delivery Gap"]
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
# 15. MARKET-WISE LOGISTICS EFFICIENCY
# ==========================================

market_delay = (
    filtered_df.groupby("Market")["Delivery Gap"]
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
# 16. TOP 10 COUNTRIES WITH HIGHEST DELAY
# ==========================================

st.subheader("Top 10 Countries with Highest Delay")

country_delay = (
    filtered_df.groupby("Order Country")["Delivery Gap"]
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
# 17. MARKET VS SHIPPING MODE HEATMAP
# ==========================================

st.subheader("Market vs Shipping Mode Heatmap")

heatmap = pd.pivot_table(
    filtered_df,
    values="Delivery Gap",
    index="Market",
    columns="Shipping Mode",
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
# 18. CUSTOMER SEGMENT ANALYSIS
# ==========================================

st.subheader("Customer Segment-wise Delivery Performance")

customer_delay = (
    filtered_df.groupby("Customer Segment")["Delivery Gap"]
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
# 19. FILTERED DATA TABLE
# ==========================================

st.header("📋 Filtered Order Details")

st.dataframe(filtered_df, use_container_width=True)

# ==========================================
# END OF DASHBOARD
# ==========================================

st.success("Dashboard loaded successfully!")
