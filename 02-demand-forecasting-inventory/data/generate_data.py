"""Generate two years of synthetic store-item daily sales and an inventory snapshot."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
HOLIDAYS = {
    "2024-01-01", "2024-01-26", "2024-03-08", "2024-05-01", "2024-06-09", "2024-10-09", "2024-12-25", "2024-12-26",
    "2025-01-01", "2025-01-26", "2025-03-08", "2025-05-01", "2025-06-09", "2025-10-09", "2025-12-25", "2025-12-26",
}
STORES = {"Kampala Central": 1.35, "Entebbe": 0.86, "Jinja": 0.74, "Mbarara": 0.68}
PRODUCTS = {"Coffee": 15, "Rice": 10, "Cooking oil": 7}


def main() -> None:
    rng = np.random.default_rng(202)
    dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    rows = []
    for store, store_scale in STORES.items():
        for sku, base in PRODUCTS.items():
            for date in dates:
                day = date.dayofyear
                weekday_factor = [0.9, 0.92, 0.95, 1.0, 1.08, 1.22, 1.18][date.weekday()]
                annual_factor = 1 + 0.18 * np.sin(2 * np.pi * (day - 35) / 365.25)
                holiday = int(date.strftime("%Y-%m-%d") in HOLIDAYS)
                promotion = int(rng.random() < 0.07)
                holiday_factor = 1.45 if holiday else 1.0
                promotion_factor = 1.28 if promotion else 1.0
                mean = base * store_scale * weekday_factor * annual_factor * holiday_factor * promotion_factor
                rows.append(
                    {
                        "date": date,
                        "store": store,
                        "sku": sku,
                        "units_sold": int(rng.poisson(mean)),
                        "is_holiday": holiday,
                        "promotion": promotion,
                    }
                )
    data = pd.DataFrame(rows)
    for store, alias in [("Kampala Central", " kampala central "), ("Entebbe", "ENTEBBE")]:
        indices = data.index[data["store"].eq(store)][:12]
        data.loc[indices, "store"] = alias
    missing = rng.choice(data.index, size=48, replace=False)
    data.loc[missing, "units_sold"] = np.nan
    messy = pd.concat([data, data.sample(30, random_state=202)], ignore_index=True)

    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    messy.to_csv(data_dir / "daily_sales_messy.csv", index=False, date_format="%Y-%m-%d")
    latest = data.copy()
    latest["store"] = latest["store"].astype(str).str.strip()
    recent = latest[latest["date"] >= latest["date"].max() - np.timedelta64(27, "D")]
    inventory = (
        recent.groupby(["store", "sku"], as_index=False)["units_sold"]
        .mean()
        .rename(columns={"units_sold": "recent_daily_demand"})
    )
    inventory["on_hand_units"] = np.maximum(
        0,
        np.round(inventory["recent_daily_demand"] * rng.uniform(2.5, 11, len(inventory))),
    ).astype(int)
    inventory.to_csv(data_dir / "inventory_snapshot.csv", index=False)
    print(f"Generated {len(messy):,} messy daily records plus a {len(inventory)}-row inventory snapshot.")


if __name__ == "__main__":
    main()
