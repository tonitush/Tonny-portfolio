"""Clean, train, evaluate, explain, and save a churn risk model."""

from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier


ROOT = Path(__file__).resolve().parents[1]
FEATURES = ["tenure_months", "monthly_bill", "contract_type", "support_tickets_90d", "autopay"]
NUMERIC = ["tenure_months", "monthly_bill", "support_tickets_90d"]
CATEGORICAL = ["contract_type", "autopay"]
CONTRACT_MAP = {
    "month-to-month": "Month-to-month",
    "month to month": "Month-to-month",
    "m2m": "Month-to-month",
    "one year": "One year",
    "12 month": "One year",
    "annual": "One year",
    "two year": "Two year",
    "24-month": "Two year",
}


def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.drop_duplicates(subset="customer_id", keep="first").copy()
    frame["contract_type"] = (
        frame["contract_type"].astype("string").str.strip().str.lower().map(CONTRACT_MAP)
    )
    frame["contract_type"] = frame["contract_type"].fillna("Unknown")
    frame["autopay"] = frame["autopay"].astype("string").str.strip().str.lower()
    frame["autopay"] = frame["autopay"].map({"yes": "Yes", "no": "No"}).fillna("Unknown")
    for column in NUMERIC:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame[column] = frame[column].fillna(frame[column].median())
    return frame


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(ROOT / "data" / "telecom_customers_messy.csv")
    clean = clean_data(raw)
    clean.to_csv(output_dir / "clean_customers.csv", index=False)

    x_train, x_test, y_train, y_test = train_test_split(
        clean[FEATURES],
        clean["churned"],
        test_size=0.25,
        random_state=101,
        stratify=clean["churned"],
    )
    preprocessor = ColumnTransformer(
        [
            ("numeric", StandardScaler(), NUMERIC),
            ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ],
        verbose_feature_names_out=False,
    )
    positive_weight = (y_train == 0).sum() / (y_train == 1).sum()
    model = Pipeline(
        [
            ("features", preprocessor),
            (
                "classifier",
                XGBClassifier(
                    n_estimators=180,
                    max_depth=3,
                    learning_rate=0.045,
                    min_child_weight=4,
                    subsample=0.85,
                    colsample_bytree=0.9,
                    reg_lambda=1.5,
                    scale_pos_weight=positive_weight,
                    eval_metric="logloss",
                    random_state=101,
                    n_jobs=2,
                ),
            ),
        ]
    )
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    top_risk_count = max(1, int(np.ceil(0.2 * len(y_test))))
    top_risk_indices = np.argsort(probabilities)[::-1][:top_risk_count]
    top_risk_churns = int(y_test.iloc[top_risk_indices].sum())
    total_churns = int(y_test.sum())
    metrics = pd.DataFrame(
        [
            ("test_customers", len(y_test)),
            ("churn_prevalence", y_test.mean()),
            ("roc_auc", roc_auc_score(y_test, probabilities)),
            ("average_precision", average_precision_score(y_test, probabilities)),
            ("precision_at_0_5", classification_report(y_test, predictions, output_dict=True)["1"]["precision"]),
            ("recall_at_0_5", classification_report(y_test, predictions, output_dict=True)["1"]["recall"]),
            ("top_20pct_churn_capture", top_risk_churns / total_churns),
            ("top_20pct_capture_lift_vs_random", top_risk_churns / total_churns / 0.2),
        ],
        columns=["metric", "value"],
    )
    metrics.to_csv(output_dir / "model_metrics.csv", index=False)

    fpr, tpr, _ = roc_curve(y_test, probabilities)
    precision, recall, _ = precision_recall_curve(y_test, probabilities)
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    axes[0].plot(fpr, tpr, color="#1d4ed8", label=f"ROC AUC = {roc_auc_score(y_test, probabilities):.3f}")
    axes[0].plot([0, 1], [0, 1], "--", color="#94a3b8")
    axes[0].set(title="Churn discrimination", xlabel="False positive rate", ylabel="True positive rate")
    axes[0].legend(frameon=False)
    axes[1].plot(recall, precision, color="#157347", label=f"Average precision = {average_precision_score(y_test, probabilities):.3f}")
    axes[1].axhline(y_test.mean(), linestyle="--", color="#94a3b8", label="Churn prevalence")
    axes[1].set(title="Precision–recall trade-off", xlabel="Recall", ylabel="Precision")
    axes[1].legend(frameon=False)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "roc_pr_curves.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    transformed_test = preprocessor.transform(x_test)
    feature_names = preprocessor.get_feature_names_out()
    explainer = shap.TreeExplainer(model.named_steps["classifier"])
    shap_values = explainer.shap_values(transformed_test[:600], check_additivity=False)
    if isinstance(shap_values, list):
        shap_values = shap_values[-1]
    figure = plt.figure(figsize=(9, 5))
    shap.summary_plot(
        shap_values,
        transformed_test[:600],
        feature_names=feature_names,
        plot_type="bar",
        show=False,
        max_display=10,
    )
    plt.title("Mean absolute SHAP impact on churn score")
    plt.tight_layout()
    plt.savefig(output_dir / "shap_feature_importance.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "feature_names": feature_names.tolist(),
            "baseline_churn_rate": float(y_train.mean()),
        },
        output_dir / "churn_model.joblib",
    )
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
