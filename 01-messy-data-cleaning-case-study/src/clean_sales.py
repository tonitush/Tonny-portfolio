"""Generate a messy order export, clean it with Python and SQLite, and report quality."""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"
SEED = 41


def generate_raw_data() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    random.seed(SEED)
    size = 500
    dates = pd.date_range("2025-01-01", "2025-06-30", freq="D")
    categories = ["Electronics", "Home", "Beauty", "Sports"]
    rows = []
    for index in range(size):
        order_date = pd.Timestamp(rng.choice(dates))
        date_text = random.choice(
            [
                order_date.strftime("%Y-%m-%d"),
                order_date.strftime("%m/%d/%Y"),
                order_date.strftime("%d-%b-%Y"),
            ]
        )
        category = random.choice(categories)
        category = random.choice(
            [category, category.lower(), f" {category.upper()} ", category.replace(" ", "-")]
        )
        rows.append(
            {
                "transaction_id": f"T{index + 1:05d}",
                "customer_id": f"C{rng.integers(1, 180):04d}",
                "order_date": date_text,
                "category": category,
                "quantity": int(rng.integers(1, 8)),
                "unit_price": round(float(rng.uniform(8, 320)), 2),
            }
        )
    raw = pd.DataFrame(rows)
    for column, fraction in [("order_date", 0.025), ("category", 0.045), ("quantity", 0.035), ("unit_price", 0.04)]:
        raw.loc[rng.choice(raw.index, int(size * fraction), replace=False), column] = np.nan
    duplicates = raw.sample(20, random_state=SEED)
    return pd.concat([raw, duplicates], ignore_index=True)


def quality_row(frame: pd.DataFrame, stage: str, key: str) -> dict[str, object]:
    return {
        "stage": stage,
        "row_count": len(frame),
        "null_percentage": round(float(frame.isna().sum().sum() / frame.size * 100), 2),
        "duplicate_rows": int(frame.duplicated(subset=[key]).sum()),
    }


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    raw = generate_raw_data()
    raw.to_csv(DATA / "raw_sales.csv", index=False)
    before = quality_row(raw, "Before cleaning", "transaction_id")

    staged = raw.copy()
    staged["order_date"] = pd.to_datetime(staged["order_date"], errors="coerce", format="mixed").dt.strftime("%Y-%m-%d")
    with sqlite3.connect(":memory:") as connection:
        staged.to_sql("staged_sales", connection, index=False)
        sql_path = ROOT / "src" / "clean_sales.sql"
        connection.executescript(sql_path.read_text(encoding="utf-8"))
        cleaned = pd.read_sql_query("SELECT * FROM cleaned_sales ORDER BY transaction_id", connection)
    cleaned.to_csv(OUTPUTS / "cleaned_sales.csv", index=False)
    after = quality_row(cleaned, "After cleaning", "transaction_id")
    quality = pd.DataFrame([before, after])
    quality.to_csv(OUTPUTS / "data_quality_before_after.csv", index=False)

    figure, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    colors = ["#d97706", "#16803c"]
    axes[0].bar(quality["stage"], quality["row_count"], color=colors)
    axes[0].set_title("Rows")
    axes[1].bar(quality["stage"], quality["null_percentage"], color=colors)
    axes[1].set_title("Null cells (%)")
    axes[2].bar(quality["stage"], quality["duplicate_rows"], color=colors)
    axes[2].set_title("Duplicate transaction IDs")
    for axis in axes:
        axis.tick_params(axis="x", rotation=20)
        axis.spines[["top", "right"]].set_visible(False)
    figure.suptitle("Order export quality: before and after cleaning")
    figure.tight_layout()
    figure.savefig(OUTPUTS / "data_quality_before_after.png", dpi=170, bbox_inches="tight")
    plt.close(figure)
    print(quality.to_string(index=False))


if __name__ == "__main__":
    main()
