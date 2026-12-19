"""Generate a messy but reproducible synthetic subscription churn dataset."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    rng = np.random.default_rng(101)
    size = 6000
    tenure = rng.integers(0, 73, size)
    monthly_bill = np.clip(rng.normal(82, 27, size), 18, 185)
    contract = rng.choice(["Month-to-month", "One year", "Two year"], size, p=[0.58, 0.27, 0.15])
    support = rng.poisson(1.15, size)
    autopay = rng.choice(["Yes", "No"], size, p=[0.62, 0.38])
    contract_effect = np.select(
        [contract == "Month-to-month", contract == "Two year"],
        [1.0, -0.75],
        default=-0.1,
    )
    log_odds = (
        -1.85
        + contract_effect
        + 0.025 * (monthly_bill - 80)
        - 0.035 * (tenure - 24)
        + 0.32 * support
        + 0.62 * (autopay == "No")
    )
    churn_probability = 1 / (1 + np.exp(-log_odds))
    data = pd.DataFrame(
        {
            "customer_id": [f"S{index + 1:06d}" for index in range(size)],
            "tenure_months": tenure,
            "monthly_bill": monthly_bill.round(2),
            "contract_type": contract,
            "support_tickets_90d": support,
            "autopay": autopay,
            "churned": rng.binomial(1, churn_probability),
        }
    )

    labels = {
        "Month-to-month": ["Month-to-month", "month to month", "M2M"],
        "One year": ["One year", "12 month", "Annual"],
        "Two year": ["Two year", "24-month", "two year"],
    }
    for index, value in data["contract_type"].items():
        data.at[index, "contract_type"] = rng.choice(labels[value])
    data["autopay"] = data["autopay"].map({"Yes": " yes ", "No": "NO"})
    for column, fraction in [
        ("tenure_months", 0.025),
        ("monthly_bill", 0.035),
        ("contract_type", 0.02),
        ("autopay", 0.015),
    ]:
        missing_indices = rng.choice(data.index, int(size * fraction), replace=False)
        data.loc[missing_indices, column] = np.nan
    messy = pd.concat([data, data.sample(40, random_state=101)], ignore_index=True)

    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    messy.to_csv(data_dir / "telecom_customers_messy.csv", index=False)
    print(f"Generated {len(messy):,} rows including 40 duplicate customer records.")


if __name__ == "__main__":
    main()
