import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import requests
import zipfile
import io

# Load Dataset
#df = pd.read_csv("APL_Logistics.csv", encoding='latin1')

zip_url = "https://github.com/Prajakta12P/Delivery-Performance-Delay-Risk-and-Logistics-Efficiency-Analysis-in-Global-Supply-Chain-Operations/blob/main/APL_Logistics12.zip"

response = requests.get(zip_url)
response.raise_for_status()

# Read ZIP file
with zipfile.ZipFile(io.BytesIO(response.content), 'r') as zip_ref:

    # Display files inside ZIP
    st.write("Files inside ZIP:", zip_ref.namelist())

    # Read CSV file
    with zip_ref.open("APL_Logistics12.csv") as file:
        df = pd.read_csv(file)

# Display dataset
st.dataframe(df)


# Delivery Gap
df['Delivery Gap'] = df['Days for shipping (real)'] - df['Days for shipment (scheduled)']

# Delivery Category
def delivery_status(gap):
    if gap < 0:
        return "Early"
    elif gap == 0:
        return "On-time"
    else:
        return "Delayed"

df['Delivery Category'] = df['Delivery Gap'].apply(delivery_status)

st.title("🚚 Delivery Performance Dashboard")

# ================= KPI ====================

total_orders = len(df)
on_time = len(df[df['Delivery Category']=="On-time"])
late = len(df[df['Delivery Category']=="Delayed"])
avg_delay = df['Delivery Gap'].mean()

col1,col2,col3,col4 = st.columns(4)

col1.metric("Total Orders", total_orders)

col2.metric(
    "On-Time Delivery %",
    f"{(on_time/total_orders)*100:.2f}%"
)

col3.metric(
    "Late Deliveries",
    late
)

col4.metric(
    "Average Delay",
    f"{avg_delay:.2f} Days"
)

st.divider()
#=================
status = df['Delivery Category'].value_counts()

fig, ax = plt.subplots(figsize=(6,4))

ax.bar(status.index, status.values)

ax.set_title("On-Time vs Late Delivery")
ax.set_xlabel("Delivery Category")
ax.set_ylabel("Orders")

st.pyplot(fig)
#==============================
st.subheader("Late Delivery Risk Distribution")

risk = df['Late_delivery_risk'].value_counts()

labels = ["No Risk","Late Risk"]

fig, ax = plt.subplots(figsize=(5,5))

ax.pie(
    risk.values,
    labels=labels,
    autopct="%1.1f%%",
    startangle=90
)

ax.set_title("Late Delivery Risk")

st.pyplot(fig)
#============================
st.subheader("Delivery Gap Distribution")

fig, ax = plt.subplots(figsize=(8,5))

ax.hist(
    df['Delivery Gap'],
    bins=20
)

ax.set_title("Delivery Gap Histogram")
ax.set_xlabel("Delay Gap (Days)")
ax.set_ylabel("Frequency")

st.pyplot(fig)

#====================
st.subheader("Average Delay Scorecard")

col1,col2,col3 = st.columns(3)

col1.metric(
    "Maximum Delay",
    f"{df['Delivery Gap'].max()} Days"
)

col2.metric(
    "Minimum Delay",
    f"{df['Delivery Gap'].min()} Days"
)

col3.metric(
    "Average Delay",
    f"{df['Delivery Gap'].mean():.2f} Days"
)
#===============
#Mode Wise Delay Performance
#====================
st.header("🚚 Shipping Mode Comparison")

shipping_delay = df.groupby("Shipping Mode")["Delivery Gap"].mean().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(8,5))
shipping_delay.plot(kind="bar", ax=ax)

ax.set_title("Average Delivery Gap by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Average Delay (Days)")
ax.grid(axis='y', linestyle='--', alpha=0.5)

st.pyplot(fig)
#===================
#SLA Compliance by Shipping Mode
#================================
st.subheader("SLA Compliance by Shipping Mode")

sla = df.groupby("Shipping Mode")["Late_delivery_risk"].mean()*100
sla = sla.sort_values()

fig, ax = plt.subplots(figsize=(8,5))
sla.plot(kind="bar", color="green", ax=ax)

ax.set_title("Late Delivery Risk (%) by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Late Delivery Risk (%)")
ax.grid(axis='y', linestyle='--', alpha=0.5)

st.pyplot(fig)
#======================
st.subheader("Delivery Status by Shipping Mode")

status = pd.crosstab(df["Shipping Mode"], df["Delivery Category"])

fig, ax = plt.subplots(figsize=(9,6))
status.plot(kind="bar", stacked=True, ax=ax)

ax.set_title("Delivery Status by Shipping Mode")
ax.set_xlabel("Shipping Mode")
ax.set_ylabel("Orders")
ax.legend(title="Delivery Category")

st.pyplot(fig)
#====================
st.header("🌍 Regional & Market Analysis")

region_delay = df.groupby("Order Region")["Delivery Gap"].mean().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(12,6))
region_delay.plot(kind="bar", ax=ax)

ax.set_title("Average Delivery Gap by Order Region")
ax.set_xlabel("Order Region")
ax.set_ylabel("Average Delay (Days)")
ax.grid(axis='y', linestyle='--', alpha=0.5)

st.pyplot(fig)
#=====================
market_delay = df.groupby("Market")["Delivery Gap"].mean().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(8,5))
market_delay.plot(kind="bar", color="orange", ax=ax)

ax.set_title("Market-wise Logistics Efficiency")
ax.set_xlabel("Market")
ax.set_ylabel("Average Delay (Days)")
ax.grid(axis='y', linestyle='--', alpha=0.5)

st.pyplot(fig)
#========================
st.subheader("Top 10 Countries with Highest Delay")

country_delay = df.groupby("Order Country")["Delivery Gap"].mean().sort_values(ascending=False).head(10)

fig, ax = plt.subplots(figsize=(10,5))
country_delay.plot(kind="bar", color="red", ax=ax)

ax.set_title("Top 10 High Delay Countries")
ax.set_xlabel("Country")
ax.set_ylabel("Average Delay (Days)")
ax.grid(axis='y', linestyle='--', alpha=0.5)

st.pyplot(fig)
#========================
st.subheader("Market vs Shipping Mode Heatmap")

heatmap = pd.pivot_table(
    df,
    values="Delivery Gap",
    index="Market",
    columns="Shipping Mode",
    aggfunc="mean"
)

fig, ax = plt.subplots(figsize=(8,5))

im = ax.imshow(heatmap, aspect='auto')

ax.set_xticks(range(len(heatmap.columns)))
ax.set_xticklabels(heatmap.columns, rotation=45)

ax.set_yticks(range(len(heatmap.index)))
ax.set_yticklabels(heatmap.index)

plt.colorbar(im)

ax.set_title("Average Delivery Gap Heatmap")

st.pyplot(fig)
#============user Capabilities==================





st.sidebar.title("🔍 Dashboard Filters")

# Shipping Mode Filter
shipping_mode = st.sidebar.multiselect(
    "Select Shipping Mode",
    options=sorted(df["Shipping Mode"].dropna().unique()),
    default=sorted(df["Shipping Mode"].dropna().unique())
)

# Market Filter
market = st.sidebar.multiselect(
    "Select Market",
    options=sorted(df["Market"].dropna().unique()),
    default=sorted(df["Market"].dropna().unique())
)

# Order Region Filter
region = st.sidebar.multiselect(
    "Select Order Region",
    options=sorted(df["Order Region"].dropna().unique()),
    default=sorted(df["Order Region"].dropna().unique())
)

# Customer Segment Filter
customer_segment = st.sidebar.multiselect(
    "Select Customer Segment",
    options=sorted(df["Customer Segment"].dropna().unique()),
    default=sorted(df["Customer Segment"].dropna().unique())
)
#================ Date Selector============
# Convert date column to datetime
df['order date (DateOrders)'] = pd.to_datetime(
    df['order date (DateOrders)']
)

# Date Range Filter
date_range = st.sidebar.date_input(
    "Select Date Range",
    [
        df['order date (DateOrders)'].min(),
        df['order date (DateOrders)'].max()
    ]
)
#======date filter=========
filtered_df = filtered_df[
    (filtered_df["order date (DateOrders)"] >= pd.to_datetime(date_range[0])) &
    (filtered_df["order date (DateOrders)"] <= pd.to_datetime(date_range[1]))
]
# KPIs
total_orders = len(filtered_df)
avg_delay = filtered_df["Delivery Gap"].mean()

# Charts
shipping_delay = filtered_df.groupby("Shipping Mode")["Delivery Gap"].mean()

region_delay = filtered_df.groupby("Order Region")["Delivery Gap"].mean()

market_delay = filtered_df.groupby("Market")["Delivery Gap"].mean()

customer_delay = filtered_df.groupby("Customer Segment")["Delivery Gap"].mean()

risk = filtered_df["Late_delivery_risk"].value_counts()
