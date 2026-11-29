
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import zipfile
import io

st.set_page_config(
    page_title="APL Logistics Dashboard",
    page_icon="🚚",
    layout="wide"
)

st.title("🚚 APL Logistics")
st.subheader(
    "Delivery Performance, Delay Risk & Logistics Efficiency Analysis"
)

# ---------------- DATA LOADING ----------------


# ---------------- DATA LOADING ----------------

import os

@st.cache_data
def load_data():
    dataset_path = "APL_Logistics12.zip"

    if not os.path.exists(dataset_path):
        raise FileNotFoundError(
            f"Dataset not found: {dataset_path}"
        )

    if dataset_path.endswith(".zip"):
        with zipfile.ZipFile(dataset_path) as z:

            csv_files = [
                f for f in z.namelist()
                if f.lower().endswith(".csv")
            ]

            if not csv_files:
                raise ValueError("No CSV file found in ZIP.")

            frames = [
                pd.read_csv(z.open(f), low_memory=False)
                for f in csv_files
            ]

            return pd.concat(frames, ignore_index=True)

    return pd.read_csv(dataset_path, low_memory=False)


try:
    df = load_data()

    st.success("APL Logistics Dataset Loaded Successfully!")

except Exception as e:
    st.error(f"Unable to load dataset: {e}")
    st.stop()


# ---------------- DATA CLEANING ----------------

df.columns = df.columns.str.strip()

required = [
    "Days for shipping (real)",
    "Days for shipment (scheduled)"
]

missing = [c for c in required if c not in df.columns]

if missing:
    st.error(f"Missing required columns: {missing}")
    st.stop()

for col in required:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=required).copy()

df = df[
    (df["Days for shipping (real)"] >= 0) &
    (df["Days for shipment (scheduled)"] >= 0)
].copy()

# ---------------- DELAY CALCULATION ----------------

df["Delay Gap"] = (
    df["Days for shipping (real)"] -
    df["Days for shipment (scheduled)"]
)

df["Delivery Category"] = np.select(
    [
        df["Delay Gap"] > 0,
        df["Delay Gap"] == 0
    ],
    [
        "Delayed",
        "On-time"
    ],
    default="Early"
)

if "Late_delivery_risk" in df.columns:
    df["Late_delivery_risk"] = pd.to_numeric(
        df["Late_delivery_risk"], errors="coerce"
    )

# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.header("Dashboard Filters")

filtered = df.copy()

def filter_column(data, column, label):
    if column in data.columns:
        options = sorted(
            data[column].dropna().astype(str).unique()
        )
        selected = st.sidebar.multiselect(
            label,
            options,
            default=options
        )
        return data[
            data[column].astype(str).isin(selected)
        ]

    return data

filtered = filter_column(
    filtered, "Shipping Mode", "Shipping Mode"
)

filtered = filter_column(
    filtered, "Order Region", "Order Region"
)

filtered = filter_column(
    filtered, "Market", "Market"
)

filtered = filter_column(
    filtered, "Customer Segment", "Customer Segment"
)

# Date filter when an order date is available
date_col = next(
    (c for c in ["order date (DateOrders)", "Order Date", "order_date"]
     if c in filtered.columns),
    None
)

if date_col:
    filtered[date_col] = pd.to_datetime(
        filtered[date_col], errors="coerce"
    )

    dates = filtered[date_col].dropna()

    if not dates.empty:
        date_range = st.sidebar.date_input(
            "Order Date Range",
            value=(dates.min().date(), dates.max().date())
        )

        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            filtered = filtered[
                filtered[date_col].dt.date.between(
                    date_range[0], date_range[1]
                )
            ]

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------- KPI CALCULATIONS ----------------

total = len(filtered)

on_time = (filtered["Delay Gap"] <= 0).sum()
delayed = (filtered["Delay Gap"] > 0).sum()
early = (filtered["Delay Gap"] < 0).sum()

on_time_rate = on_time / total * 100
delay_rate = delayed / total * 100
avg_delay = filtered["Delay Gap"].clip(lower=0).mean()

st.caption(f"Analysis based on {total:,} valid shipment records.")

# ---------------- DASHBOARD TABS ----------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview",
    "⚠️ Delay Risk",
    "🚢 Shipping Mode",
    "🌍 Regional Analysis",
    "👥 Customer Analysis"
])

# ================= OVERVIEW =================

with tab1:
    st.header("Delivery Performance Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Shipments", f"{total:,}")
    c2.metric("On-Time Delivery", f"{on_time_rate:.2f}%")
    c3.metric("Delayed Shipments", f"{delay_rate:.2f}%")
    c4.metric("Average Delay", f"{avg_delay:.2f} days")

    performance = pd.DataFrame({
        "Delivery Category": ["On-time", "Delayed", "Early"],
        "Shipments": [
            on_time,
            delayed,
            early
        ]
    })

    fig = px.pie(
        performance,
        names="Delivery Category",
        values="Shipments",
        title="Delivery Performance Distribution",
        color="Delivery Category",
        color_discrete_map={
            "On-time": "#16A34A",
            "Delayed": "#DC2626",
            "Early": "#2563EB"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Delivery Delay Distribution")

    fig = px.histogram(
        filtered,
        x="Delay Gap",
        color="Delivery Category",
        nbins=30,
        title="Actual vs Scheduled Shipping Days"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Dataset Preview")
    st.dataframe(filtered.head(100), use_container_width=True)

# ================= DELAY RISK =================

with tab2:
    st.header("Delay Risk Analysis")

    if "Late_delivery_risk" in filtered.columns:
        risk_data = filtered.dropna(
            subset=["Late_delivery_risk"]
        )

        if not risk_data.empty:
            risk_data["Risk Category"] = (
                risk_data["Late_delivery_risk"]
                .map({0: "Low Risk", 1: "High Risk"})
                .fillna("Unknown")
            )

            risk_count = risk_data["Risk Category"].value_counts()

            fig = px.pie(
                values=risk_count.values,
                names=risk_count.index,
                title="Late Delivery Risk Distribution"
            )

            st.plotly_chart(fig, use_container_width=True)

            risk_ratio = (
                risk_data["Late_delivery_risk"].eq(1).mean()
                * 100
            )

            st.metric(
                "Late Delivery Risk Ratio",
                f"{risk_ratio:.2f}%"
            )

            fig = px.histogram(
                risk_data,
                x="Delay Gap",
                color="Risk Category",
                nbins=30,
                title="Delay Gap by Late Delivery Risk"
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No valid late delivery risk values.")
    else:
        st.warning("Late_delivery_risk column not available.")

    st.subheader("Delayed Shipment Records")

    st.dataframe(
        filtered[filtered["Delay Gap"] > 0].head(100),
        use_container_width=True
    )

# ================= SHIPPING MODE =================

with tab3:
    st.header("Shipping Mode Efficiency")

    if "Shipping Mode" in filtered.columns:
        mode_analysis = (
            filtered.groupby("Shipping Mode")
            .agg(
                Total_Shipments=("Delay Gap", "size"),
                Average_Delay=("Delay Gap", lambda x: x.clip(lower=0).mean()),
                Delayed_Shipments=("Delay Gap", lambda x: (x > 0).sum()),
                On_Time=("Delay Gap", lambda x: (x <= 0).sum())
            )
            .reset_index()
        )

        mode_analysis["On_Time_Rate"] = (
            mode_analysis["On_Time"] /
            mode_analysis["Total_Shipments"] * 100
        )

        st.dataframe(
            mode_analysis.round(2),
            use_container_width=True
        )

        fig = px.bar(
            mode_analysis,
            x="Shipping Mode",
            y="Average_Delay",
            color="Shipping Mode",
            title="Average Delay by Shipping Mode"
        )

        st.plotly_chart(fig, use_container_width=True)

        fig = px.bar(
            mode_analysis,
            x="Shipping Mode",
            y="On_Time_Rate",
            color="Shipping Mode",
            title="On-Time Delivery Rate by Shipping Mode"
        )

        st.plotly_chart(fig, use_container_width=True)

# ================= REGIONAL ANALYSIS =================

with tab4:
    st.header("Regional & Market Analysis")

    if "Order Region" in filtered.columns:
        region_analysis = (
            filtered.groupby("Order Region")
            .agg(
                Total_Shipments=("Delay Gap", "size"),
                Average_Delay=("Delay Gap", lambda x: x.clip(lower=0).mean()),
                Delayed_Shipments=("Delay Gap", lambda x: (x > 0).sum())
            )
            .reset_index()
        )

        region_analysis["Delay Rate"] = (
            region_analysis["Delayed_Shipments"] /
            region_analysis["Total_Shipments"] * 100
        )

        st.dataframe(
            region_analysis.round(2),
            use_container_width=True
        )

        fig = px.bar(
            region_analysis.sort_values(
                "Delay Rate", ascending=False
            ),
            x="Order Region",
            y="Delay Rate",
            color="Delay Rate",
            title="Regional Delay Rate (%)",
            color_continuous_scale="Reds"
        )

        st.plotly_chart(fig, use_container_width=True)

    if "Market" in filtered.columns:
        market_analysis = (
            filtered.groupby("Market")
            .agg(
                Total_Shipments=("Delay Gap", "size"),
                Average_Delay=("Delay Gap", lambda x: x.clip(lower=0).mean()),
                Delayed_Shipments=("Delay Gap", lambda x: (x > 0).sum())
            )
            .reset_index()
        )

        market_analysis["Delay Rate"] = (
            market_analysis["Delayed_Shipments"] /
            market_analysis["Total_Shipments"] * 100
        )

        fig = px.bar(
            market_analysis,
            x="Market",
            y="Delay Rate",
            color="Market",
            title="Market-wise Delay Performance"
        )

        st.plotly_chart(fig, use_container_width=True)

    if "Order Country" in filtered.columns:
        country = (
            filtered.groupby("Order Country")
            .agg(
                Shipments=("Delay Gap", "size"),
                Average_Delay=("Delay Gap", lambda x: x.clip(lower=0).mean()),
                Delayed=("Delay Gap", lambda x: (x > 0).sum())
            )
            .reset_index()
        )

        country["Delay Rate"] = (
            country["Delayed"] / country["Shipments"] * 100
        )

        fig = px.choropleth(
            country,
            locations="Order Country",
            locationmode="country names",
            color="Delay Rate",
            hover_name="Order Country",
            hover_data=["Shipments", "Average_Delay"],
            color_continuous_scale="Reds",
            title="Country-wise Delivery Delay Risk"
        )

        st.plotly_chart(fig, use_container_width=True)

# ================= CUSTOMER ANALYSIS =================

with tab5:
    st.header("Customer Segment Analysis")

    if "Customer Segment" in filtered.columns:
        segment_analysis = (
            filtered.groupby("Customer Segment")
            .agg(
                Total_Shipments=("Delay Gap", "size"),
                Average_Delay=("Delay Gap", lambda x: x.clip(lower=0).mean()),
                Delayed_Shipments=("Delay Gap", lambda x: (x > 0).sum())
            )
            .reset_index()
        )

        segment_analysis["Delay Rate"] = (
            segment_analysis["Delayed_Shipments"] /
            segment_analysis["Total_Shipments"] * 100
        )

        st.dataframe(
            segment_analysis.round(2),
            use_container_width=True
        )

        fig = px.bar(
            segment_analysis,
            x="Customer Segment",
            y="Delay Rate",
            color="Customer Segment",
            title="Customer Segment-wise Delay Rate"
        )

        st.plotly_chart(fig, use_container_width=True)

    if "Sales" in filtered.columns:
        st.metric(
            "Total Sales",
            f"{filtered['Sales'].sum():,.2f}"
        )

    if "Order Profit Per Order" in filtered.columns:
        st.metric(
            "Total Order Profit",
            f"{filtered['Order Profit Per Order'].sum():,.2f}"
        )

# ---------------- DOWNLOAD REPORT ----------------

st.sidebar.divider()

csv = filtered.to_csv(index=False).encode("utf-8")

st.sidebar.download_button(
    label="📥 Download Filtered CSV",
    data=csv,
    file_name="APL_Logistics_Analysis.csv",
    mime="text/csv"
)

st.sidebar.success("Dashboard Ready")
