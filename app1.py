
import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import zipfile
import io

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Logistics Analytics Dashboard",
    page_icon="🚚",
    layout="wide"
)

# ==========================================
# CUSTOM DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #0E1726;
    color: white;
}
[data-testid="stSidebar"] {
    background-color: #14243A;
}
[data-testid="stMetric"] {
    background-color: #1B2D45;
    border: 1px solid #30445E;
    padding: 18px;
    border-radius: 12px;
}
[data-testid="stMetricLabel"] {
    color: #B8C8D9;
}
[data-testid="stMetricValue"] {
    color: white;
}
h1, h2, h3 {
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# LOAD DATASET FROM GITHUB
# ==========================================

@st.cache_data
def load_data():

    url = "https://raw.githubusercontent.com/Prajakta12P/Delivery-Performance-Delay-Risk-and-Logistics-Efficiency-Analysis-in-Global-Supply-Chain-Operations/main/APL_Logistics12.zip"

    response = requests.get(url, timeout=60)
    response.raise_for_status()

    if not zipfile.is_zipfile(io.BytesIO(response.content)):
        raise ValueError("Downloaded file is not a valid ZIP. Check GitHub ZIP URL.")

    with zipfile.ZipFile(io.BytesIO(response.content)) as z:

        csv_files = [
            f for f in z.namelist()
            if f.lower().endswith(".csv")
        ]

        if not csv_files:
            raise ValueError("CSV file not found in ZIP.")

        with z.open(csv_files[0]) as f:
            data = pd.read_csv(f, encoding="latin1")

    return data


try:
    df = load_data()
except Exception as e:
    st.error(f"Dataset loading error: {e}")
    st.stop()


# ==========================================
# DATA CLEANING
# ==========================================

df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.replace(r"\s+", " ", regex=True)
)

def normalize(name):
    return "".join(
        c.lower() for c in str(name) if c.isalnum()
    )

column_map = {
    normalize(c): c for c in df.columns
}

def get_col(name):
    return column_map.get(normalize(name))

real_col = get_col("Days for shipping (real)")
scheduled_col = get_col("Days for shipment (scheduled)")
date_col = (
    get_col("order date (DateOrders)")
    or get_col("Order Date")
    or get_col("DateOrders")
    or get_col("order date")
)
shipping_col = get_col("Shipping Mode")
market_col = get_col("Market")
region_col = get_col("Order Region")
segment_col = get_col("Customer Segment")
risk_col = get_col("Late_delivery_risk")
country_col = get_col("Order Country")

required = {
    "Real shipping days": real_col,
    "Scheduled shipping days": scheduled_col,
    "Order date": date_col,
    "Shipping Mode": shipping_col,
    "Market": market_col,
    "Order Region": region_col,
    "Customer Segment": segment_col,
    "Late delivery risk": risk_col,
    "Order Country": country_col
}

missing = [name for name, col in required.items() if col is None]

if missing:
    st.error(f"Missing dataset columns: {missing}")
    st.write("Available columns:", df.columns.tolist())
    st.stop()

df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
df[real_col] = pd.to_numeric(df[real_col], errors="coerce")
df[scheduled_col] = pd.to_numeric(df[scheduled_col], errors="coerce")
df[risk_col] = pd.to_numeric(df[risk_col], errors="coerce")

df = df.dropna(subset=[date_col, real_col, scheduled_col])

df["Delivery Gap"] = df[real_col] - df[scheduled_col]

df["Delivery Category"] = df["Delivery Gap"].apply(
    lambda x: "Early" if x < 0 else "On-time" if x == 0 else "Delayed"
)

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("🚚 LOGISTICS ANALYTICS")
st.sidebar.caption("Global Supply Chain Dashboard")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Executive Overview",
        "Delivery Performance",
        "Shipping Analysis",
        "Regional Analysis",
        "Delay Risk Analysis",
        "Customer Analysis",
        "Order Details"
    ]
)

st.sidebar.divider()
st.sidebar.header("🔍 Dashboard Filters")

# ==========================================
# FILTERS
# ==========================================

shipping_mode = st.sidebar.multiselect(
    "Select Shipping Mode",
    sorted(df[shipping_col].dropna().unique()),
    default=sorted(df[shipping_col].dropna().unique())
)

market = st.sidebar.multiselect(
    "Select Market",
    sorted(df[market_col].dropna().unique()),
    default=sorted(df[market_col].dropna().unique())
)

region = st.sidebar.multiselect(
    "Select Order Region",
    sorted(df[region_col].dropna().unique()),
    default=sorted(df[region_col].dropna().unique())
)

customer_segment = st.sidebar.multiselect(
    "Select Customer Segment",
    sorted(df[segment_col].dropna().unique()),
    default=sorted(df[segment_col].dropna().unique())
)

min_date = df[date_col].min().date()
max_date = df[date_col].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# ==========================================
# APPLY FILTERS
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

st.sidebar.metric("Filtered Orders", len(filtered_df))

if filtered_df.empty:
    st.warning("No records found. Please change the filters.")
    st.stop()

# ==========================================
# KPI CALCULATIONS
# ==========================================

total = len(filtered_df)

on_time = (
    filtered_df["Delivery Category"] == "On-time"
).sum()

early = (
    filtered_df["Delivery Category"] == "Early"
).sum()

late = (
    filtered_df["Delivery Category"] == "Delayed"
).sum()

avg_delay = filtered_df["Delivery Gap"].mean()

on_time_pct = on_time / total * 100

# ==========================================
# CHART FUNCTION
# ==========================================

def show_chart(fig, height=400):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#14243A",
        plot_bgcolor="#14243A",
        font_color="white",
        height=height,
        margin=dict(l=30, r=30, t=55, b=40)
    )
    st.plotly_chart(fig, use_container_width=True)

def show_kpis():

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("📦 Total Orders", f"{total:,}")
    c2.metric("✅ On-Time Delivery", f"{on_time_pct:.2f}%")
    c3.metric("⚠️ Late Deliveries", f"{late:,}")
    c4.metric("⏱️ Average Delay", f"{avg_delay:.2f} Days")

# ==========================================
# EXECUTIVE OVERVIEW
# ==========================================

if page == "Executive Overview":

    st.title("📊 Executive Overview")
    st.caption("Global Delivery Performance & Logistics Intelligence")

    show_kpis()

    st.divider()

    c1, c2 = st.columns(2)

    with c1:

        st.subheader("Delivery Status Distribution")

        status = filtered_df["Delivery Category"].value_counts()

        fig = px.pie(
            names=status.index,
            values=status.values,
            hole=0.5,
            color=status.index,
            color_discrete_map={
                "Early": "#38BDF8",
                "On-time": "#34D399",
                "Delayed": "#F87171"
            }
        )

        show_chart(fig)

    with c2:

        st.subheader("Late Delivery Risk")

        risk = filtered_df[risk_col].value_counts().sort_index()

        fig = px.pie(
            names=[
                "No Risk" if x == 0 else "Late Risk" if x == 1 else str(x)
                for x in risk.index
            ],
            values=risk.values,
            hole=0.5
        )

        show_chart(fig)

    c1, c2 = st.columns(2)

    with c1:

        st.subheader("Delivery Gap Distribution")

        fig = px.histogram(
            filtered_df,
            x="Delivery Gap",
            nbins=25,
            color_discrete_sequence=["#38BDF8"]
        )

        show_chart(fig)

    with c2:

        st.subheader("Average Delay by Shipping Mode")

        data = (
            filtered_df.groupby(shipping_col)["Delivery Gap"]
            .mean()
            .reset_index()
        )

        fig = px.bar(
            data,
            x=shipping_col,
            y="Delivery Gap",
            color="Delivery Gap",
            color_continuous_scale="Blues"
        )

        show_chart(fig)

    st.subheader("Delivery Summary")

    c1, c2, c3 = st.columns(3)

    c1.metric("Early Deliveries", early)
    c2.metric("On-Time Deliveries", on_time)
    c3.metric("Delayed Deliveries", late)


# ==========================================
# DELIVERY PERFORMANCE
# ==========================================

elif page == "Delivery Performance":

    st.title("📦 Delivery Performance Analysis")

    show_kpis()

    c1, c2 = st.columns(2)

    with c1:

        status = filtered_df["Delivery Category"].value_counts()

        fig = px.bar(
            x=status.index,
            y=status.values,
            labels={"x": "Delivery Status", "y": "Orders"},
            color=status.index
        )

        show_chart(fig)

    with c2:

        fig = px.histogram(
            filtered_df,
            x="Delivery Gap",
            nbins=30,
            color_discrete_sequence=["#FBBF24"]
        )

        show_chart(fig)

    st.subheader("Delivery Gap Scorecard")

    a, b, c = st.columns(3)

    a.metric("Maximum Delay", f"{filtered_df['Delivery Gap'].max():.2f} Days")
    b.metric("Minimum Gap", f"{filtered_df['Delivery Gap'].min():.2f} Days")
    c.metric("Average Gap", f"{avg_delay:.2f} Days")


# ==========================================
# SHIPPING ANALYSIS
# ==========================================

elif page == "Shipping Analysis":

    st.title("🚚 Shipping Mode Analysis")

    shipping = filtered_df.groupby(shipping_col).agg(
        Average_Delay=("Delivery Gap", "mean"),
        Orders=("Delivery Gap", "count"),
        Late_Risk=(risk_col, "mean")
    ).reset_index()

    shipping["Late_Risk"] *= 100

    c1, c2 = st.columns(2)

    with c1:

        fig = px.bar(
            shipping,
            x=shipping_col,
            y="Average_Delay",
            color="Average_Delay",
            color_continuous_scale="Reds"
        )

        st.subheader("Average Delay by Shipping Mode")
        show_chart(fig)

    with c2:

        fig = px.bar(
            shipping,
            x=shipping_col,
            y="Late_Risk",
            color="Late_Risk",
            color_continuous_scale="Oranges"
        )

        st.subheader("Late Delivery Risk by Shipping Mode")
        show_chart(fig)

    st.subheader("Shipping Mode Performance Table")
    st.dataframe(shipping, use_container_width=True)


# ==========================================
# REGIONAL ANALYSIS
# ==========================================

elif page == "Regional Analysis":

    st.title("🌍 Regional & Market Analysis")

    c1, c2 = st.columns(2)

    with c1:

        data = filtered_df.groupby(region_col)["Delivery Gap"].mean().reset_index()

        fig = px.bar(
            data,
            x="Delivery Gap",
            y=region_col,
            orientation="h",
            color="Delivery Gap",
            color_continuous_scale="Reds"
        )

        st.subheader("Average Delay by Region")
        show_chart(fig, 500)

    with c2:

        data = filtered_df.groupby(market_col)["Delivery Gap"].mean().reset_index()

        fig = px.bar(
            data,
            x=market_col,
            y="Delivery Gap",
            color="Delivery Gap",
            color_continuous_scale="Blues"
        )

        st.subheader("Market-wise Logistics Efficiency")
        show_chart(fig)

    st.subheader("Top 10 Countries with Highest Delay")

    country = (
        filtered_df.groupby(country_col)["Delivery Gap"]
        .mean()
        .reset_index()
        .sort_values("Delivery Gap", ascending=False)
        .head(10)
    )

    fig = px.bar(
        country,
        x="Delivery Gap",
        y=country_col,
        orientation="h",
        color="Delivery Gap",
        color_continuous_scale="Reds"
    )

    fig.update_yaxes(categoryorder="total ascending")
    show_chart(fig, 500)

    st.subheader("Market vs Shipping Mode Heatmap")

    heatmap = pd.pivot_table(
        filtered_df,
        values="Delivery Gap",
        index=market_col,
        columns=shipping_col,
        aggfunc="mean"
    )

    fig = px.imshow(
        heatmap,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="YlOrRd"
    )

    show_chart(fig, 450)


# ==========================================
# DELAY RISK ANALYSIS
# ==========================================

elif page == "Delay Risk Analysis":

    st.title("⚠️ Delay Risk Analysis")

    c1, c2 = st.columns(2)

    with c1:

        risk = filtered_df[risk_col].value_counts().sort_index()

        fig = px.pie(
            names=[
                "No Risk" if x == 0 else "Late Risk" if x == 1 else str(x)
                for x in risk.index
            ],
            values=risk.values,
            hole=0.5
        )

        st.subheader("Late Delivery Risk Distribution")
        show_chart(fig)

    with c2:

        risk_mode = (
            filtered_df.groupby(shipping_col)[risk_col]
            .mean()
            .mul(100)
            .reset_index(name="Risk Percentage")
        )

        fig = px.bar(
            risk_mode,
            x=shipping_col,
            y="Risk Percentage",
            color="Risk Percentage",
            color_continuous_scale="Reds"
        )

        st.subheader("Risk by Shipping Mode")
        show_chart(fig)

    st.subheader("Delivery Gap by Risk")

    fig = px.box(
        filtered_df,
        x=risk_col,
        y="Delivery Gap",
        color=risk_col
    )

    show_chart(fig)


# ==========================================
# CUSTOMER ANALYSIS
# ==========================================

elif page == "Customer Analysis":

    st.title("👥 Customer Segment Analysis")

    data = (
        filtered_df.groupby(segment_col)["Delivery Gap"]
        .mean()
        .reset_index()
    )

    fig = px.bar(
        data,
        x=segment_col,
        y="Delivery Gap",
        color="Delivery Gap",
        color_continuous_scale="Purples"
    )

    st.subheader("Average Delivery Gap by Customer Segment")
    show_chart(fig)

    status = pd.crosstab(
        filtered_df[segment_col],
        filtered_df["Delivery Category"]
    ).reset_index()

    long_data = status.melt(
        id_vars=segment_col,
        var_name="Delivery Category",
        value_name="Orders"
    )

    fig = px.bar(
        long_data,
        x=segment_col,
        y="Orders",
        color="Delivery Category",
        barmode="stack"
    )

    st.subheader("Customer Delivery Status")
    show_chart(fig)


# ==========================================
# ORDER DETAILS
# ==========================================

elif page == "Order Details":

    st.title("📋 Order Details")

    st.write(f"Total Records: {len(filtered_df):,}")

    st.dataframe(
        filtered_df,
        use_container_width=True,
        height=500
    )

    st.download_button(
        "📥 Download Filtered Dataset",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="delivery_performance.csv",
        mime="text/csv"
    )


# ==========================================
# FOOTER
# ==========================================

st.sidebar.divider()
st.sidebar.caption("Built with Streamlit & Python")
st.sidebar.caption("Global Supply Chain Analytics")
