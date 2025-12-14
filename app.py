"""
Sales Dashboard (Streamlit)

How to run:
1. Create virtualenv (optional) and install requirements:
   pip install -r requirements.txt
2. Run:
   streamlit run app.py

Expectations about dataset:
- CSV or XLSX.
- Ideally contains: a date column, a numeric sales/revenue column, product/item column, region/branch column.
- Column names commonly: date, order_date, sales, revenue, amount, product, product_name, category, region, state, city.
The app will try to auto-detect likely columns but you can override via sidebar selectors.
"""

from typing import Optional, List
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import io
from datetime import datetime

st.set_page_config(page_title="Sales Dashboard", layout="wide", initial_sidebar_state="expanded")


# ---------- Helpers ----------
@st.cache_data
def load_data(uploaded_file) -> pd.DataFrame:
    if uploaded_file is None:
        return pd.DataFrame()
    name = uploaded_file.name.lower()
    try:
        if name.endswith(".csv"):
            df = pd.read_csv(uploaded_file, low_memory=False)
        elif name.endswith((".xls", ".xlsx")):
            df = pd.read_excel(uploaded_file)
        else:
            # try csv fallback
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, low_memory=False)
    except Exception as e:
        st.error(f"Could not read file: {e}")
        return pd.DataFrame()
    return df


def guess_columns(df: pd.DataFrame):
    # returns guesses for date_col, sales_col, product_col, region_col
    cols = [c.lower() for c in df.columns]
    def find(candidates: List[str]) -> Optional[str]:
        for cand in candidates:
            for orig in df.columns:
                if cand in orig.lower():
                    return orig
        return None

    date_col = find(["date", "order_date", "orderdate", "sale_date", "transaction_date", "timestamp"])
    sales_col = find(["sales", "revenue", "amount", "total", "price", "order_value"])
    product_col = find(["product", "item", "sku", "product_name", "title", "category"])
    region_col = find(["region", "state", "city", "country", "branch", "location"])
    return date_col, sales_col, product_col, region_col


def parse_dates(df: pd.DataFrame, date_col: Optional[str]) -> pd.DataFrame:
    if date_col is None:
        return df
    try:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    except Exception:
        # fallback: try infer
        df[date_col] = pd.to_datetime(df[date_col], infer_datetime_format=True, errors="coerce")
    return df


def safe_numeric(df: pd.DataFrame, col: Optional[str]) -> pd.Series:
    if col is None:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[col], errors="coerce")


# ---------- UI ----------
st.sidebar.title("Upload & Options")
uploaded_file = st.sidebar.file_uploader("Upload CSV or Excel", type=["csv", "xls", "xlsx"])

df = load_data(uploaded_file)

if df.empty:
    st.title("Sales Dashboard")
    st.write("Upload a CSV or XLSX file with your sales data to start analysis.")
    st.caption("If you want an example dataset, drop a message and I can provide one.")
    st.stop()

st.sidebar.success("File loaded: " + uploaded_file.name)

# Show top-level info
st.header("Sales Dashboard — Quick Overview")
col1, col2 = st.columns([1, 2])
with col1:
    st.subheader("Dataset info")
    st.write(f"Rows: {df.shape[0]} — Columns: {df.shape[1]}")
    if st.checkbox("Show raw data (first 50 rows)"):
        st.dataframe(df.head(50))
with col2:
    st.subheader("Column names")
    st.write(list(df.columns))

# Auto-detect columns (user can override)
suggest_date, suggest_sales, suggest_product, suggest_region = guess_columns(df)
st.sidebar.markdown("### Column selectors (auto-detected — change if needed)")
date_col = st.sidebar.selectbox("Date column", options=[None] + list(df.columns), index=(1 + list(df.columns).index(suggest_date) if suggest_date in df.columns else 0))
sales_col = st.sidebar.selectbox("Sales / Revenue column", options=[None] + list(df.columns), index=(1 + list(df.columns).index(suggest_sales) if suggest_sales in df.columns else 0))
product_col = st.sidebar.selectbox("Product / Item column", options=[None] + list(df.columns), index=(1 + list(df.columns).index(suggest_product) if suggest_product in df.columns else 0))
region_col = st.sidebar.selectbox("Region / Location column", options=[None] + list(df.columns), index=(1 + list(df.columns).index(suggest_region) if suggest_region in df.columns else 0))

# Preprocess
df = parse_dates(df, date_col)
df[sales_col] = safe_numeric(df, sales_col) if sales_col else None

# Basic checks
st.sidebar.markdown("### Data cleaning")
drop_na_sales = st.sidebar.checkbox("Drop rows with missing sales", value=True)
drop_na_date = st.sidebar.checkbox("Drop rows with missing date", value=False)

if drop_na_sales and sales_col:
    before = len(df)
    df = df[df[sales_col].notna()]
    after = len(df)
    st.sidebar.write(f"Dropped {before-after} rows (sales missing)")

if drop_na_date and date_col:
    before = len(df)
    df = df[df[date_col].notna()]
    after = len(df)
    st.sidebar.write(f"Dropped {before-after} rows (date missing)")

# Filters (date range, product, region)
st.sidebar.markdown("### Filters")
if date_col and df[date_col].notna().any():
    min_date = df[date_col].min()
    max_date = df[date_col].max()
    date_range = st.sidebar.date_input("Date range", value=(min_date.date() if pd.notna(min_date) else datetime.today().date(),
                                                            max_date.date() if pd.notna(max_date) else datetime.today().date()))
    # apply date filter
    if len(date_range) == 2:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        df = df[(df[date_col] >= start) & (df[date_col] <= end)]
else:
    st.sidebar.info("No date column selected or dates couldn't be parsed.")

if product_col:
    products = df[product_col].dropna().unique().tolist()
    selected_products = st.sidebar.multiselect("Products (filter)", options=products, default=products if len(products)<=10 else products[:10])
    if selected_products:
        df = df[df[product_col].isin(selected_products)]

if region_col:
    regions = df[region_col].dropna().unique().tolist()
    selected_regions = st.sidebar.multiselect("Regions (filter)", options=regions, default=regions if len(regions)<=10 else regions[:10])
    if selected_regions:
        df = df[df[region_col].isin(selected_regions)]

# ---------- Analyses & Visualizations ----------
st.markdown("## Key metrics")
k1, k2, k3, k4 = st.columns(4)
total_sales = float(df[sales_col].sum()) if sales_col and sales_col in df.columns else np.nan
orders = int(len(df))
avg_order = float(df[sales_col].mean()) if sales_col and sales_col in df.columns else np.nan
unique_products = int(df[product_col].nunique()) if product_col and product_col in df.columns else np.nan

k1.metric("Total Sales", f"{total_sales:,.2f}")
k2.metric("Orders / Rows", f"{orders:,}")
k3.metric("Average Order Value", f"{avg_order:,.2f}")
k4.metric("Unique Products", f"{unique_products:,}")

# Time series plot
st.markdown("### Sales over time")
if date_col and sales_col and date_col in df.columns:
    # aggregate by day / month depending on range length
    df_ts = df[[date_col, sales_col]].dropna()
    date_span_days = (df_ts[date_col].max() - df_ts[date_col].min()).days if not df_ts.empty else 0
    if date_span_days <= 120:
        df_agg = df_ts.groupby(pd.Grouper(key=date_col, freq="D")).sum().reset_index()
        x_title = "Day"
    elif date_span_days <= 365*2:
        df_agg = df_ts.groupby(pd.Grouper(key=date_col, freq="W")).sum().reset_index()
        x_title = "Week"
    else:
        df_agg = df_ts.groupby(pd.Grouper(key=date_col, freq="M")).sum().reset_index()
        x_title = "Month"

    fig_ts = px.line(df_agg, x=date_col, y=sales_col, title=f"Sales by {x_title}", markers=True)
    fig_ts.update_layout(hovermode="x unified")
    st.plotly_chart(fig_ts, use_container_width=True)
else:
    st.info("Please select valid Date and Sales columns to see time series.")

# Top products
st.markdown("### Top products by sales")
if product_col and sales_col and product_col in df.columns:
    top_n = st.slider("How many top products?", min_value=3, max_value=50, value=10)
    agg_prod = df.groupby(product_col)[sales_col].sum().sort_values(ascending=False).reset_index().head(top_n)
    fig_prod = px.bar(agg_prod, x=product_col, y=sales_col, title=f"Top {top_n} Products by Sales", text=sales_col)
    fig_prod.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_prod, use_container_width=True)
else:
    st.info("Select Product and Sales columns to view top products.")

# Region heatmap / choropleth-like
st.markdown("### Region × Product pivot (heatmap)")
if region_col and product_col and sales_col and region_col in df.columns:
    pivot = df.pivot_table(values=sales_col, index=region_col, columns=product_col, aggfunc="sum", fill_value=0)
    # show top regions & products to keep heatmap readable
    max_cells = 50
    top_regions = pivot.sum(axis=1).sort_values(ascending=False).head(10).index
    top_products = pivot.sum(axis=0).sort_values(ascending=False).head(10).index
    pivot_small = pivot.loc[top_regions, top_products]
    fig_heat = px.imshow(pivot_small, labels=dict(x="Product", y="Region", color="Sales"), aspect="auto",
                        title="Sales heatmap (top regions × products)")
    st.plotly_chart(fig_heat, use_container_width=True)
    with st.expander("Show pivot table (full)"):
        st.dataframe(pivot.style.format("{:,.2f}"))
else:
    st.info("Select Region, Product, and Sales columns to view region-product heatmap.")

# Distribution of order values
st.markdown("### Distribution of sales / order values")
if sales_col and sales_col in df.columns:
    fig_hist = px.histogram(df, x=sales_col, nbins=50, marginal="box", title="Distribution of Sales/Order Value")
    st.plotly_chart(fig_hist, use_container_width=True)
else:
    st.info("Select a Sales column to view distribution.")

# Aggregations and table
st.markdown("### Aggregations")
agg_option = st.radio("Aggregate by", options=["None", "By Product", "By Region", "By Product & Region", "By Date (monthly)"], index=0, horizontal=True)

if agg_option == "None":
    st.write("No aggregation selected. Use filters at left to refine dataset.")
elif agg_option == "By Product" and product_col:
    agg_df = df.groupby(product_col)[sales_col].agg(['sum','mean','count']).sort_values('sum', ascending=False).reset_index()
    st.dataframe(agg_df.style.format({ 'sum': '{:,.2f}', 'mean': '{:,.2f}' }))
elif agg_option == "By Region" and region_col:
    agg_df = df.groupby(region_col)[sales_col].agg(['sum','mean','count']).sort_values('sum', ascending=False).reset_index()
    st.dataframe(agg_df.style.format({ 'sum': '{:,.2f}', 'mean': '{:,.2f}' }))
elif agg_option == "By Product & Region" and product_col and region_col:
    agg_df = df.groupby([product_col, region_col])[sales_col].agg(['sum','mean','count']).sort_values('sum', ascending=False).reset_index()
    st.dataframe(agg_df.style.format({ 'sum': '{:,.2f}', 'mean': '{:,.2f}' }))
elif agg_option == "By Date (monthly)" and date_col:
    tmp = df[[date_col, sales_col]].dropna()
    tmp = tmp.set_index(date_col).resample('M').sum().reset_index()
    tmp[date_col] = tmp[date_col].dt.to_period('M').astype(str)
    st.dataframe(tmp.style.format({sales_col: '{:,.2f}'}))
else:
    st.info("Aggregation requires the relevant columns to be selected.")

# Download aggregated results
st.markdown("### Export")
if 'agg_df' in locals():
    to_download = agg_df.copy()
    buffer = io.BytesIO()
    to_download.to_csv(buffer, index=False)
    buffer.seek(0)
    st.download_button("Download aggregated CSV", data=buffer, file_name="aggregated_sales.csv", mime="text/csv")
else:
    # allow download of cleaned filtered dataset
    buffer = io.BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    st.download_button("Download filtered dataset (CSV)", data=buffer, file_name="filtered_sales.csv", mime="text/csv")

# Quick diagnostics & tips
st.markdown("### Diagnostics & Tips")
with st.expander("Missing values & data types"):
    types = pd.DataFrame({"dtype": df.dtypes, "missing": df.isna().sum(), "unique": df.nunique()})
    st.dataframe(types)
with st.expander("Recommendations"):
    st.write("""
    - Ensure your date column is in ISO format (YYYY-MM-DD) for best parsing.
    - Make sure numeric sales amounts don't contain currency symbols; if they do, remove them or parse appropriately.
    - If your dataset is large (>200k rows), consider sampling or aggregate in your database before uploading.
    - Want more? I can add forecasting, cohort analysis, or conversion funnels — tell me which features you want next.
    """)

st.markdown("---")
st.caption("Built with Streamlit · Upload your sales file and explore trends.")
