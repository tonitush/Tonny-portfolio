"""Interactive store-and-product demand forecast and replenishment view."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parent
FORECAST_PATH = ROOT / "outputs" / "daily_forecast.csv"
SALES_PATH = ROOT / "outputs" / "clean_daily_sales.csv"
REORDER_PATH = ROOT / "outputs" / "reorder_recommendations.csv"


@st.cache_data
def load_data():
    forecast = pd.read_csv(FORECAST_PATH, parse_dates=["date"])
    sales = pd.read_csv(SALES_PATH, parse_dates=["date"])
    reorder = pd.read_csv(REORDER_PATH)
    return forecast, sales, reorder


st.set_page_config(page_title="Demand and inventory planner", layout="wide")
st.title("Demand forecast & inventory planner")
st.caption("Synthetic multi-store daily sales · 28-day forecast · cost-sensitive replenishment")
if not FORECAST_PATH.exists() or not SALES_PATH.exists() or not REORDER_PATH.exists():
    st.error("Forecast artifacts are missing. Run `python src/forecast_inventory.py` from this project folder first.")
    st.stop()

forecast, sales, reorder = load_data()
store = st.selectbox("Store", sorted(forecast["store"].unique()))
sku = st.selectbox("Product", sorted(forecast.loc[forecast["store"].eq(store), "sku"].unique()))
selected_forecast = forecast[(forecast["store"] == store) & (forecast["sku"] == sku)].sort_values("date")
selected_sales = sales[(sales["store"] == store) & (sales["sku"] == sku)].tail(90).sort_values("date")
recommendation = reorder[(reorder["store"] == store) & (reorder["sku"] == sku)].iloc[0]

chart = go.Figure()
chart.add_trace(go.Scatter(
    x=selected_sales["date"],
    y=selected_sales["units_sold"],
    name="Actual daily sales",
    mode="lines",
    line=dict(color="#64748b"),
))
chart.add_trace(go.Scatter(
    x=selected_forecast["date"],
    y=selected_forecast["predicted_units"],
    name="Forecast demand",
    mode="lines",
    line=dict(color="#1d4ed8", width=3),
))
chart.update_layout(
    title=f"{store} · {sku}",
    xaxis_title="Date",
    yaxis_title="Units per day",
    hovermode="x unified",
    legend=dict(orientation="h"),
)
st.plotly_chart(chart, width="stretch")

first, second, third = st.columns(3)
first.metric("On hand", f"{int(recommendation['on_hand_units']):,} units")
second.metric("7-day demand + safety stock", f"{int(recommendation['target_inventory_units']):,} units")
third.metric("Recommended reorder", f"{int(recommendation['reorder_quantity_units']):,} units")
st.caption(
    f"Order-up-to level balances ${recommendation['stockout_cost_per_unit']:.0f} stockout cost against "
    f"${recommendation['holding_cost_per_unit']:.0f} holding cost per unit over a 7-day supplier lead time."
)
