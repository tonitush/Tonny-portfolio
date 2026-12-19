"""Build reproducible retail data, KPI summaries, and an interactive Plotly dashboard."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px


ROOT = Path(__file__).resolve().parents[1]
SEED = 303


def create_sales() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    regions = {
        "Central": ["Kampala Central", "Entebbe"],
        "Eastern": ["Jinja", "Mbale"],
        "Northern": ["Gulu", "Lira"],
        "Western": ["Mbarara", "Fort Portal"],
    }
    products = {
        "Fresh produce": ["Coffee", "Tea", "Mangoes", "Rice"],
        "Household": ["Soap", "Cookware", "Detergent", "Bedding"],
        "Electronics": ["Phone", "Radio", "Solar lamp", "Headphones"],
    }
    rows = []
    for row in range(6000):
        region = rng.choice(list(regions))
        store = rng.choice(regions[region])
        category = rng.choice(list(products))
        product = rng.choice(products[category])
        units = int(rng.integers(1, 6))
        unit_price = float(rng.choice([12000, 18000, 25000, 48000, 75000, 110000, 180000]))
        discount = float(rng.choice([0, 0, 0.05, 0.1, 0.15]))
        cost_rate = float(rng.uniform(0.52, 0.79))
        rows.append(
            {
                "order_id": f"R{row + 1:06d}",
                "order_date": rng.choice(pd.date_range("2025-01-01", "2026-06-30", freq="D")),
                "customer_id": f"C{int(rng.integers(1, 1600)):05d}",
                "region": region,
                "store": store,
                "category": category,
                "product": product,
                "units": units,
                "unit_price_ugx": unit_price,
                "discount_pct": discount,
                "net_sales_ugx": round(units * unit_price * (1 - discount), 2),
                "gross_profit_ugx": round(units * unit_price * (1 - discount - cost_rate), 2),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    data_dir = ROOT / "data"
    output_dir = ROOT / "outputs"
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    sales = create_sales()
    sales["order_date"] = pd.to_datetime(sales["order_date"])
    sales.to_csv(data_dir / "retail_transactions.csv", index=False)

    period_sales = sales["net_sales_ugx"].sum()
    kpis = pd.DataFrame(
        [
            ("Net sales", period_sales, "Sum of line sales after discounts, UGX"),
            ("Orders", sales["order_id"].nunique(), "Distinct order IDs in the period"),
            ("Active customers", sales["customer_id"].nunique(), "Distinct customers with at least one order in the period"),
            ("Average order value", period_sales / sales["order_id"].nunique(), "Net sales divided by distinct orders, UGX"),
            ("Gross margin", sales["gross_profit_ugx"].sum() / period_sales, "Gross profit divided by net sales"),
        ],
        columns=["kpi", "value", "definition"],
    )
    kpis.to_csv(output_dir / "kpi_summary.csv", index=False)

    monthly = sales.assign(month=sales["order_date"].dt.to_period("M").astype(str)).groupby("month", as_index=False)["net_sales_ugx"].sum()
    figure, axis = plt.subplots(figsize=(9, 4.5))
    axis.plot(monthly["month"], monthly["net_sales_ugx"] / 1_000_000, color="#1d4ed8", marker="o")
    axis.set(title="Monthly net sales", xlabel="Month", ylabel="Net sales (UGX millions)")
    axis.tick_params(axis="x", rotation=45)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "monthly_sales.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    hierarchy = sales.groupby(["region", "store", "product"], as_index=False).agg(
        net_sales_ugx=("net_sales_ugx", "sum"),
        gross_profit_ugx=("gross_profit_ugx", "sum"),
        orders=("order_id", "nunique"),
    )
    chart = px.sunburst(
        hierarchy,
        path=["region", "store", "product"],
        values="net_sales_ugx",
        color="gross_profit_ugx",
        color_continuous_scale="RdYlGn",
        hover_data={"orders": True, "gross_profit_ugx": ":,.0f", "net_sales_ugx": ":,.0f"},
        title="Explore net sales: region → store → product",
    )
    chart.update_layout(margin=dict(t=55, l=10, r=10, b=10), coloraxis_colorbar_title="Gross profit (UGX)")
    kpi_cards = "".join(
        f'<article><span>{row.kpi}</span><strong>{row.value:.1%}</strong><small>{row.definition}</small></article>'
        if row.kpi == "Gross margin"
        else f'<article><span>{row.kpi}</span><strong>{row.value:,.0f}</strong><small>{row.definition}</small></article>'
        for row in kpis.itertuples()
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retail executive KPI dashboard</title>
<style>
body{{font-family:Arial,sans-serif;max-width:1180px;margin:32px auto;padding:0 20px;color:#172033;background:#f8fafc}}
h1{{margin-bottom:6px}} .note{{color:#475569;margin:0 0 20px}} .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
article{{background:white;border:1px solid #e2e8f0;border-radius:10px;padding:16px;display:grid;gap:8px}} article span,small{{color:#475569}} article strong{{font-size:1.35rem}}
.chart{{background:white;border:1px solid #e2e8f0;border-radius:10px;padding:6px;margin-top:18px}}
</style></head><body>
<h1>Retail performance at a glance</h1>
<p class="note">Reporting window: {sales['order_date'].min():%d %b %Y}–{sales['order_date'].max():%d %b %Y}. Click a region, then a store, to inspect product sales.</p>
<section class="cards">{kpi_cards}</section><section class="chart">{chart.to_html(full_html=False, include_plotlyjs=True)}</section>
<p class="note">Gross margin excludes operating expenses, tax, and inventory shrinkage. Compare like-for-like periods before changing store targets.</p>
</body></html>"""
    html = "\n".join(line.rstrip() for line in html.splitlines()) + "\n"
    (output_dir / "dashboard.html").write_text(html, encoding="utf-8")
    print(f"Built {len(sales):,} transaction lines; net sales UGX {period_sales:,.0f}.")


if __name__ == "__main__":
    main()
