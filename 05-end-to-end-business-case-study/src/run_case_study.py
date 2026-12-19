"""Run a synthetic customer churn pipeline from a messy export to recommendations."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import PercentFormatter
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import ConfusionMatrixDisplay, accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
SEED = 505


def generate_raw_data() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    size = 2500
    tenure = rng.integers(1, 73, size=size)
    charges = np.clip(rng.normal(58000, 18000, size=size), 15000, 130000).round(0)
    tickets = rng.poisson(1.3, size=size)
    contract = rng.choice(["Monthly", "Annual", "Two year"], size=size, p=[0.57, 0.28, 0.15])
    autopay = rng.choice(["Yes", "No"], size=size, p=[0.63, 0.37])
    log_odds = -1.55 + 0.75 * (contract == "Monthly") - 0.55 * (contract == "Two year") - 0.026 * (tenure - 24) + 0.62 * tickets + 0.42 * (autopay == "No") + (charges - 58000) / 65000
    churn_probability = 1 / (1 + np.exp(-log_odds))
    raw = pd.DataFrame(
        {
            "customer_id": [f"AC{index + 1:05d}" for index in range(size)],
            "tenure_months": tenure,
            "monthly_charges_ugx": charges,
            "support_tickets_90d": tickets,
            "contract_type": contract,
            "autopay": autopay,
            "churned": rng.binomial(1, churn_probability),
        }
    )
    raw["contract_type"] = raw["contract_type"].replace({"Monthly": " month-to-month ", "Annual": "12 month", "Two year": "24-month"})
    for column, fraction in [("tenure_months", 0.025), ("monthly_charges_ugx", 0.035), ("contract_type", 0.018)]:
        raw.loc[rng.choice(raw.index, int(size * fraction), replace=False), column] = np.nan
    return pd.concat([raw, raw.sample(35, random_state=SEED)], ignore_index=True)


def main() -> None:
    data_dir = ROOT / "data"
    output_dir = ROOT / "outputs"
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = generate_raw_data()
    raw.to_csv(data_dir / "raw_customer_export.csv", index=False)

    clean = raw.drop_duplicates(subset=["customer_id"], keep="first").copy()
    clean["contract_type"] = (
        clean["contract_type"].astype("string").str.strip().str.lower()
        .replace({"month-to-month": "Monthly", "12 month": "Annual", "24-month": "Two year"})
        .fillna("Unknown")
    )
    for column in ["tenure_months", "monthly_charges_ugx"]:
        clean[column] = clean[column].fillna(clean[column].median())
    clean.to_csv(output_dir / "clean_customer_data.csv", index=False)

    clean["contract_type"] = clean["contract_type"].astype(str)
    segment_rates = clean.groupby("contract_type", as_index=False)["churned"].mean().sort_values("churned", ascending=False)
    figure, axis = plt.subplots(figsize=(7, 4.3))
    sns.barplot(data=segment_rates, x="contract_type", y="churned", color="#1d4ed8", ax=axis)
    axis.set(title="Historical churn rate by contract", xlabel="Contract", ylabel="Churned customers (%)")
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "churn_by_contract.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    features = ["tenure_months", "monthly_charges_ugx", "support_tickets_90d", "contract_type", "autopay"]
    numeric = ["tenure_months", "monthly_charges_ugx", "support_tickets_90d"]
    categorical = ["contract_type", "autopay"]
    transform = ColumnTransformer(
        [("numeric", StandardScaler(), numeric), ("category", OneHotEncoder(handle_unknown="ignore"), categorical)]
    )
    model = Pipeline(
        [("features", transform), ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED))]
    )
    x_train, x_test, y_train, y_test = train_test_split(
        clean[features], clean["churned"], test_size=0.25, random_state=SEED, stratify=clean["churned"]
    )
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    metrics = pd.DataFrame(
        [
            ("test_customers", len(y_test)),
            ("test_churn_prevalence", y_test.mean()),
            ("accuracy_at_0_5_threshold", accuracy_score(y_test, predictions)),
            ("precision_at_0_5_threshold", precision_score(y_test, predictions, zero_division=0)),
            ("recall_at_0_5_threshold", recall_score(y_test, predictions, zero_division=0)),
            ("roc_auc", roc_auc_score(y_test, probabilities)),
        ],
        columns=["metric", "value"],
    )
    metrics.to_csv(output_dir / "model_metrics.csv", index=False)
    figure, axis = plt.subplots(figsize=(4.8, 4.2))
    ConfusionMatrixDisplay.from_predictions(y_test, predictions, display_labels=["Retained", "Churn"], cmap="Blues", colorbar=False, ax=axis)
    axis.set_title("Churn model: held-out customers")
    figure.tight_layout()
    figure.savefig(output_dir / "model_confusion_matrix.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    top_contract = segment_rates.iloc[0]["contract_type"]
    highest_rate = segment_rates.iloc[0]["churned"]
    auc = roc_auc_score(y_test, probabilities)
    (output_dir / "stakeholder_recommendation.md").write_text(
        f"""# Recommendation to the customer success lead

Prioritize a small, measurable retention pilot for **{top_contract}** customers, whose historical churn rate in this synthetic sample is {highest_rate:.1%}. Flag customers with repeated recent support tickets for proactive service recovery, then compare retained revenue and contact cost against a randomized holdout before scaling.

The logistic model ranks held-out churn risk with ROC AUC {auc:.2f}; it is a triage aid, not a causal explanation or an automatic cancellation rule. A 0.5 classification threshold favors finding more at-risk customers, which can create costly false alarms. Set the outreach threshold using campaign capacity and expected customer lifetime value, and monitor precision, recall, and outcomes by contract type.

**Trade-off:** broader outreach may save more customers but increases service workload and discount leakage. Start with service fixes rather than blanket discounts; test any incentive separately and stop if incremental retained margin does not cover offer and contact costs.
""",
        encoding="utf-8",
    )
    print(metrics.to_string(index=False))
    print(f"Historical highest-churn segment: {top_contract} ({highest_rate:.1%})")


if __name__ == "__main__":
    main()
