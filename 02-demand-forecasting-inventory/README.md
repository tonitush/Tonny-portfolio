# 1. Business Problem & Impact First

How much should each store reorder to cover the next supplier lead time without tying up too much cash? On this synthetic 12 store-product inventory snapshot, cost-optimized reorder targets lower modeled one-cycle inventory cost from $2,206.83 with no reorder to $581.48, a 73.7% reduction under the stated cost assumptions. The 28-day holdout forecast has 27.0% WAPE, so the cost estimate is a planning scenario, not a realized saving.

## 2. Live App Link

[Live app — `02-demand-forecasting-inventory/app.py`](https://tonny-portfolio-clrmrqfafev7p7sthq9bix.streamlit.app/)

Choose a store and product to inspect its forecast, on-hand stock, and suggested reorder quantity.

## 3. Data Source & Context

`data/daily_sales_messy.csv` contains 8,802 seeded synthetic rows for four stores and three products, covering daily sales from 1 January 2024 through 31 December 2025. The six fields are date, store, product SKU, units sold, holiday flag, and promotion flag. The file contains 30 duplicate date-store-product records, missing sales, and inconsistent store labels. `data/inventory_snapshot.csv` provides on-hand units and recent demand for the 12 store-product combinations. Holidays, promotions, sales patterns, inventory levels, and costs are simulated assumptions.

## 4. Methodology in Plain Language

The pipeline removes duplicate date-store-product rows, normalizes store names, fills missing unit counts with the store-product median (then the overall median when needed), clips negative values, and rounds sales to whole units. A random forest uses calendar, holiday, promotion, store, and product inputs. It is evaluated on the last 28 observed days rather than a random split; holdout MAE is 2.53 units and WAPE is 27.0%. The script then forecasts 28 days and estimates seven-day lead-time demand. Its reorder target balances an assumed $18 cost per unit short against $4 per excess unit using a normal approximation to forecast error; total suggested replenishment is 111 units.

To reproduce the data and outputs, run `python data/generate_data.py` followed by `python src/forecast_inventory.py` from this folder. Then start the app with `streamlit run app.py`.

## 5. Visuals

![Recent sales and 28-day demand forecast](outputs/forecast_vs_actual.png)

![Recommended replenishment quantities by store and product](outputs/reorder_quantities.png)

## 6. Actionable Recommendation & Trade-offs

Use the targets as a review queue: confirm open purchase orders, shelf counts, supplier constraints, and upcoming promotions before ordering. The modeled cost falls by about 73.7% versus no reorder and 30.0% versus ordering to mean demand, but this depends on synthetic sales, an assumed seven-day lead time, fixed stockout and holding costs, and the forecast-error approximation. Re-estimate those inputs from actual operations before using the quantities for purchasing.
