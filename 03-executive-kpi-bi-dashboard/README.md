# 1. Business Question First: Which regions, stores, and products are driving retail sales and gross profit?

## 2. Short Summary

Six thousand generated retail order lines cover four regions, eight stores, and twelve products. The dashboard summarizes sales, orders, active customers, order value, and gross margin, with a Plotly sunburst for Region → Store → Product exploration.

## 3. Live Links

- [Open the interactive KPI dashboard](outputs/dashboard.html)
- [View the KPI definitions and values](outputs/kpi_summary.csv)
- [Hosted interactive KPI dashboard](https://tonitush.github.io/Tonny-portfolio/03-executive-kpi-bi-dashboard/outputs/dashboard.html)

## 4. Data Source Context

`data/retail_transactions.csv` contains 6,000 reproducible synthetic order lines from 1 January 2025 through 30 June 2026. Its 12 fields include order and customer IDs, date, region, store, category, product, units, price, discount, net sales, and gross profit. All values are illustrative UGX amounts, not actual company results.

## 5. Documented Cleaning Decisions

The generator assigns each store to one region and calculates net sales after line-level discount. Gross profit is estimated using a generated product cost rate and excludes operating costs, taxes, and shrinkage. The dashboard aggregates order lines without dropping products or customers; all KPIs use the full generated reporting window.

## 6. Methodology in Plain Language

Run `python 03-executive-kpi-bi-dashboard/src/build_dashboard.py` from the repository root. The script creates the synthetic data, writes each KPI and its definition to `outputs/kpi_summary.csv`, plots monthly net sales, and builds a self-contained Plotly HTML dashboard. Click a region slice, then a store slice, to drill down to products; click the center to move back up.

KPI definitions:

- **Net sales:** line sales after discounts, in UGX.
- **Orders:** distinct order IDs.
- **Active customers:** distinct customers with at least one order during the full reporting period.
- **Average order value:** net sales divided by distinct orders.
- **Gross margin:** estimated gross profit divided by net sales; it is not operating margin.

**How to Read This Dashboard:** Start with the KPI cards for the overall reporting window. In the sunburst, a larger slice represents more net sales; click a region to focus on its stores, then click a store to inspect its products. The color indicates estimated gross profit, not growth, and the margin estimate excludes operating expenses, tax, and shrinkage. Use the monthly chart to spot timing changes, and compare like-for-like periods before changing targets.

## 7. Standalone Visuals

![Monthly retail net sales](outputs/monthly_sales.png)

## 8. Actionable Recommendation

Review the stores and products with high sales but weak estimated gross profit before expanding discounts or inventory. Confirm cost inputs and compare equivalent months before setting a regional target.

## 9. Last Updated Date

Last updated: 19 December 2026.
