"""Clean daily demand, evaluate a time-based forecast, and calculate reorder quantities."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).resolve().parents[1]
STORE_MAP = {
    "kampala central": "Kampala Central",
    "entebbe": "Entebbe",
    "jinja": "Jinja",
    "mbarara": "Mbarara",
}
LEAD_TIME_DAYS = 7
STOCKOUT_COST = 18.0
HOLDING_COST = 4.0


def add_calendar_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["date"] = pd.to_datetime(result["date"])
    result["day_of_week"] = result["date"].dt.dayofweek
    result["month"] = result["date"].dt.month
    result["day_of_year_sin"] = np.sin(2 * np.pi * result["date"].dt.dayofyear / 365.25)
    result["day_of_year_cos"] = np.cos(2 * np.pi * result["date"].dt.dayofyear / 365.25)
    result["is_weekend"] = result["day_of_week"].isin([5, 6]).astype(int)
    return result


def expected_inventory_cost(order_up_to: int, mean_demand: float, demand_sd: float) -> float:
    """Expected one-cycle shortage plus overage cost under a normal lead-time demand approximation."""
    sigma = max(float(demand_sd), 1e-6)
    z_score = (order_up_to - mean_demand) / sigma
    expected_shortage = sigma * norm.pdf(z_score) + (mean_demand - order_up_to) * (1 - norm.cdf(z_score))
    expected_overage = sigma * norm.pdf(z_score) + (order_up_to - mean_demand) * norm.cdf(z_score)
    return STOCKOUT_COST * expected_shortage + HOLDING_COST * expected_overage


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(ROOT / "data" / "daily_sales_messy.csv", parse_dates=["date"])
    data = raw.drop_duplicates(subset=["date", "store", "sku"], keep="first").copy()
    data["store"] = data["store"].astype(str).str.strip().str.lower().map(STORE_MAP)
    data = data.dropna(subset=["store"])
    data["units_sold"] = pd.to_numeric(data["units_sold"], errors="coerce")
    data["units_sold"] = data.groupby(["store", "sku"])["units_sold"].transform(
        lambda values: values.fillna(values.median())
    )
    data["units_sold"] = data["units_sold"].fillna(data["units_sold"].median()).clip(lower=0)
    data["units_sold"] = data["units_sold"].round()
    data.to_csv(output_dir / "clean_daily_sales.csv", index=False, date_format="%Y-%m-%d")
    featured = add_calendar_features(data)
    numeric = ["day_of_week", "month", "day_of_year_sin", "day_of_year_cos", "is_weekend", "is_holiday", "promotion"]
    categorical = ["store", "sku"]
    latest_date = featured["date"].max()
    holdout_start = latest_date - np.timedelta64(27, "D")
    train = featured[featured["date"] < holdout_start]
    test = featured[featured["date"] >= holdout_start]
    model = Pipeline(
        [
            ("features", ColumnTransformer(
                [
                    ("calendar", "passthrough", numeric),
                    ("store_product", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
                ],
                verbose_feature_names_out=False,
            )),
            ("regressor", RandomForestRegressor(
                n_estimators=180,
                min_samples_leaf=3,
                max_features=0.9,
                random_state=202,
                n_jobs=2,
            )),
        ]
    )
    model.fit(train[numeric + categorical], train["units_sold"])
    test_predictions = np.maximum(0, model.predict(test[numeric + categorical]))
    test_error = test["units_sold"].to_numpy() - test_predictions
    mae = mean_absolute_error(test["units_sold"], test_predictions)
    wape = np.abs(test_error).sum() / test["units_sold"].sum()
    metrics = pd.DataFrame([("holdout_mae_units", mae), ("holdout_wape", wape)], columns=["metric", "value"])
    metrics.to_csv(output_dir / "forecast_metrics.csv", index=False)

    future_dates = pd.date_range(latest_date + np.timedelta64(1, "D"), periods=28, freq="D")
    holiday_strings = {f"{year}-{month:02d}-{day:02d}" for year in (2024, 2025, 2026) for month, day in [(1, 1), (1, 26), (3, 8), (5, 1), (6, 9), (10, 9), (12, 25), (12, 26)]}
    pairs = data[["store", "sku"]].drop_duplicates()
    future = pairs.merge(pd.DataFrame({"date": future_dates}), how="cross")
    future["is_holiday"] = future["date"].dt.strftime("%Y-%m-%d").isin(holiday_strings).astype(int)
    future["promotion"] = 0
    future_features = add_calendar_features(future)
    future["predicted_units"] = np.maximum(
        0,
        model.predict(future_features[numeric + categorical]),
    )
    future["predicted_units"] = future["predicted_units"].round(2)
    future.to_csv(output_dir / "daily_forecast.csv", index=False, date_format="%Y-%m-%d")

    residuals = test.assign(residual=test_error).groupby(["store", "sku"])["residual"].std()
    residual_fallback = float(np.std(test_error, ddof=1))
    inventory = pd.read_csv(ROOT / "data" / "inventory_snapshot.csv")
    critical_ratio = STOCKOUT_COST / (STOCKOUT_COST + HOLDING_COST)
    z_value = float(norm.ppf(critical_ratio))
    recommendations = []
    for pair in pairs.itertuples(index=False):
        forecast_group = future[(future["store"] == pair.store) & (future["sku"] == pair.sku)].sort_values("date")
        demand_during_lead = forecast_group.head(LEAD_TIME_DAYS)["predicted_units"].sum()
        sigma_daily = residuals.get((pair.store, pair.sku), residual_fallback)
        safety_stock = z_value * sigma_daily * np.sqrt(LEAD_TIME_DAYS)
        target_inventory = int(np.ceil(demand_during_lead + safety_stock))
        stock = int(inventory.loc[(inventory["store"] == pair.store) & (inventory["sku"] == pair.sku), "on_hand_units"].iloc[0])
        mean_demand_target = int(np.ceil(demand_during_lead))
        current_cost = expected_inventory_cost(stock, demand_during_lead, sigma_daily * np.sqrt(LEAD_TIME_DAYS))
        mean_target_cost = expected_inventory_cost(mean_demand_target, demand_during_lead, sigma_daily * np.sqrt(LEAD_TIME_DAYS))
        optimized_cost = expected_inventory_cost(target_inventory, demand_during_lead, sigma_daily * np.sqrt(LEAD_TIME_DAYS))
        recommendations.append(
            {
                "store": pair.store,
                "sku": pair.sku,
                "forecast_lead_time_demand": round(float(demand_during_lead), 1),
                "safety_stock_units": round(float(safety_stock), 1),
                "target_inventory_units": target_inventory,
                "on_hand_units": stock,
                "reorder_quantity_units": max(0, target_inventory - stock),
                "expected_cost_no_reorder": round(current_cost, 2),
                "expected_cost_mean_target": round(mean_target_cost, 2),
                "expected_cost_optimized_target": round(optimized_cost, 2),
                "expected_cost_reduction_vs_no_reorder": round(current_cost - optimized_cost, 2),
                "stockout_cost_per_unit": STOCKOUT_COST,
                "holding_cost_per_unit": HOLDING_COST,
            }
        )
    reorder = pd.DataFrame(recommendations)
    reorder.to_csv(output_dir / "reorder_recommendations.csv", index=False)
    cost_summary = pd.DataFrame(
        [
            ("No reorder", reorder["expected_cost_no_reorder"].sum()),
            ("Reorder to mean demand", reorder["expected_cost_mean_target"].sum()),
            ("Cost-optimal order-up-to level", reorder["expected_cost_optimized_target"].sum()),
        ],
        columns=["policy", "expected_total_cost_per_lead_cycle"],
    )
    cost_summary.to_csv(output_dir / "inventory_cost_comparison.csv", index=False)

    example_store, example_sku = "Kampala Central", "Coffee"
    actual = data[(data["store"] == example_store) & (data["sku"] == example_sku)].tail(90)
    predicted = future[(future["store"] == example_store) & (future["sku"] == example_sku)]
    group_sigma = float(residuals.get((example_store, example_sku), residual_fallback))
    figure, axis = plt.subplots(figsize=(10, 4.5))
    axis.plot(actual["date"], actual["units_sold"], color="#64748b", label="Actual daily sales")
    axis.plot(predicted["date"], predicted["predicted_units"], color="#1d4ed8", label="28-day forecast")
    axis.fill_between(
        predicted["date"],
        np.maximum(0, predicted["predicted_units"] - 1.65 * group_sigma),
        predicted["predicted_units"] + 1.65 * group_sigma,
        color="#1d4ed8",
        alpha=0.15,
        label="Approx. 90% interval",
    )
    axis.set(title=f"Demand forecast: {example_store} · {example_sku}", xlabel="Date", ylabel="Units per day")
    axis.legend(frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "forecast_vs_actual.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(9, 4.5))
    labels = reorder["store"] + " · " + reorder["sku"]
    axis.barh(labels, reorder["reorder_quantity_units"], color="#157347")
    axis.set(title="Recommended replenishment by store and product", xlabel="Units to reorder")
    axis.invert_yaxis()
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "reorder_quantities.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    print(metrics.to_string(index=False))
    print(f"Reorder cost model: stockout ${STOCKOUT_COST:.0f}/unit, holding ${HOLDING_COST:.0f}/unit, z={z_value:.2f}.")
    print(f"Total recommended units: {reorder['reorder_quantity_units'].sum():,}.")


if __name__ == "__main__":
    main()
