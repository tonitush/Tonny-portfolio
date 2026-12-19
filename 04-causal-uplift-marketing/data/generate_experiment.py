"""Generate a randomized discount experiment with known synthetic treatment effects."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
ARCHETYPES = ["persuadable", "sure thing", "lost cause", "sleeping dog"]


def draw_customers(rng: np.random.Generator, archetype: str, size: int) -> pd.DataFrame:
    if archetype == "persuadable":
        engagement = rng.uniform(0.35, 0.68, size)
        price_sensitivity = rng.uniform(0.68, 0.98, size)
        promotion_fatigue = rng.uniform(0.05, 0.42, size)
        p_control, p_treatment = 0.25, 0.60
    elif archetype == "sure thing":
        engagement = rng.uniform(0.82, 0.99, size)
        price_sensitivity = rng.uniform(0.02, 0.38, size)
        promotion_fatigue = rng.uniform(0.02, 0.38, size)
        p_control, p_treatment = 0.78, 0.80
    elif archetype == "lost cause":
        engagement = rng.uniform(0.02, 0.22, size)
        price_sensitivity = rng.uniform(0.18, 0.62, size)
        promotion_fatigue = rng.uniform(0.05, 0.50, size)
        p_control, p_treatment = 0.08, 0.08
    else:
        engagement = rng.uniform(0.38, 0.72, size)
        price_sensitivity = rng.uniform(0.02, 0.36, size)
        promotion_fatigue = rng.uniform(0.72, 0.99, size)
        p_control, p_treatment = 0.45, 0.20

    p0 = np.clip(rng.normal(p_control, 0.025, size), 0.01, 0.99)
    p1 = np.clip(rng.normal(p_treatment, 0.035, size), 0.01, 0.99)
    return pd.DataFrame(
        {
            "true_segment": archetype,
            "engagement_score": engagement.round(3),
            "price_sensitivity": price_sensitivity.round(3),
            "promotion_fatigue": promotion_fatigue.round(3),
            "tenure_months": rng.integers(1, 73, size),
            "annual_spend": rng.normal(600 + 1700 * engagement, 120, size).clip(80, 5000).round(2),
            "p_control_truth": p0,
            "p_treatment_truth": p1,
        }
    )


def main() -> None:
    rng = np.random.default_rng(404)
    size = 8000
    archetypes = rng.choice(ARCHETYPES, size=size, p=[0.28, 0.22, 0.25, 0.25])
    chunks = [draw_customers(rng, name, int((archetypes == name).sum())) for name in ARCHETYPES]
    customers = pd.concat(chunks, ignore_index=True)
    customers = customers.iloc[rng.permutation(len(customers))].reset_index(drop=True)
    customers.insert(0, "customer_id", [f"MKT{index + 1:06d}" for index in range(size)])
    customers["channel"] = rng.choice(["Email", "Push", "SMS"], size, p=[0.48, 0.32, 0.2])
    customers["region"] = rng.choice(["Central", "East", "West", "North"], size)
    customers["treatment"] = rng.binomial(1, 0.5, size)
    probability = np.where(customers["treatment"].eq(1), customers["p_treatment_truth"], customers["p_control_truth"])
    customers["converted"] = rng.binomial(1, probability)
    customers["treatment"] = np.where(customers["treatment"].eq(1), "Discount", "Control")
    customers["treatment"] = customers["treatment"].replace(
        {"Discount": " discount ", "Control": "control"}
    )
    for column in ["engagement_score", "channel", "region"]:
        indices = rng.choice(customers.index, 40 if column == "engagement_score" else 60, replace=False)
        customers.loc[indices, column] = np.nan
    messy = pd.concat([customers, customers.sample(35, random_state=404)], ignore_index=True)

    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    messy.to_csv(data_dir / "marketing_discount_experiment_messy.csv", index=False)
    print(f"Generated {len(messy):,} rows including 35 duplicate customer records.")


if __name__ == "__main__":
    main()
