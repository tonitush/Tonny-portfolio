"""Fit two response models and evaluate targeted-discount ROI on a holdout."""

from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
NUMERIC = ["engagement_score", "price_sensitivity", "promotion_fatigue", "tenure_months", "annual_spend"]
CATEGORICAL = ["channel", "region"]
FEATURES = NUMERIC + CATEGORICAL
MARGIN_PER_CONVERSION = 100.0
DISCOUNT_COST = 12.0
PERSUADABLE_UPLIFT_THRESHOLD = 0.12


def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.drop_duplicates(subset="customer_id", keep="first").copy()
    frame["treatment"] = frame["treatment"].astype(str).str.strip().str.lower().map(
        {"discount": 1, "control": 0}
    )
    frame = frame.dropna(subset=["treatment", "converted"]).copy()
    frame["treatment"] = frame["treatment"].astype(int)
    for column in NUMERIC:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame[column] = frame[column].fillna(frame[column].median())
    for column in CATEGORICAL:
        frame[column] = frame[column].fillna(frame[column].mode().iloc[0]).astype(str).str.strip()
    frame["converted"] = frame["converted"].astype(int)
    return frame


def make_model() -> Pipeline:
    transformer = ColumnTransformer(
        [
            ("numeric", StandardScaler(), NUMERIC),
            ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ],
        verbose_feature_names_out=False,
    )
    return Pipeline(
        [
            ("features", transformer),
            ("classifier", RandomForestClassifier(
                n_estimators=220,
                min_samples_leaf=18,
                max_features=0.9,
                random_state=404,
                n_jobs=2,
            )),
        ]
    )


def assign_segments(p0: np.ndarray, p1: np.ndarray) -> np.ndarray:
    uplift = p1 - p0
    return np.select(
        [
            uplift >= PERSUADABLE_UPLIFT_THRESHOLD,
            uplift <= -0.08,
            p0 >= 0.65,
        ],
        ["Persuadable", "Sleeping dogs", "Sure things"],
        default="Lost causes",
    )


def policy_result(name: str, selected: np.ndarray, holdout: pd.DataFrame) -> dict[str, object]:
    incremental_conversions = (
        holdout.loc[selected, "p_treatment_truth"] - holdout.loc[selected, "p_control_truth"]
    ).sum()
    expected_incremental_margin = incremental_conversions * MARGIN_PER_CONVERSION
    campaign_cost = selected.sum() * DISCOUNT_COST
    net_incremental_profit = expected_incremental_margin - campaign_cost
    return {
        "policy": name,
        "customers_targeted": int(selected.sum()),
        "share_of_population_pct": 100 * selected.mean(),
        "expected_incremental_conversions": float(incremental_conversions),
        "expected_incremental_margin": float(expected_incremental_margin),
        "discount_cost": float(campaign_cost),
        "net_incremental_profit": float(net_incremental_profit),
        "roi_pct": 100 * net_incremental_profit / campaign_cost if campaign_cost else 0.0,
    }


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(ROOT / "data" / "marketing_discount_experiment_messy.csv")
    data = clean_data(raw)
    data.to_csv(output_dir / "clean_experiment.csv", index=False)
    train_idx, test_idx = train_test_split(
        data.index,
        test_size=0.25,
        random_state=404,
        stratify=data["treatment"],
    )
    train, holdout = data.loc[train_idx].copy(), data.loc[test_idx].copy()
    control_model = make_model().fit(
        train.loc[train["treatment"].eq(0), FEATURES],
        train.loc[train["treatment"].eq(0), "converted"],
    )
    treatment_model = make_model().fit(
        train.loc[train["treatment"].eq(1), FEATURES],
        train.loc[train["treatment"].eq(1), "converted"],
    )
    holdout["p_control_estimate"] = control_model.predict_proba(holdout[FEATURES])[:, 1]
    holdout["p_treatment_estimate"] = treatment_model.predict_proba(holdout[FEATURES])[:, 1]
    holdout["uplift_estimate"] = holdout["p_treatment_estimate"] - holdout["p_control_estimate"]
    holdout["predicted_segment"] = assign_segments(
        holdout["p_control_estimate"].to_numpy(),
        holdout["p_treatment_estimate"].to_numpy(),
    )
    holdout.to_csv(output_dir / "holdout_uplift_scores.csv", index=False)

    target_policy = holdout["predicted_segment"].eq("Persuadable").to_numpy()
    all_policy = np.ones(len(holdout), dtype=bool)
    roi = pd.DataFrame(
        [
            policy_result("Discount everyone", all_policy, holdout),
            policy_result("Target predicted persuadables", target_policy, holdout),
        ]
    )
    roi_improvement = roi.loc[1, "roi_pct"] - roi.loc[0, "roi_pct"]
    roi["roi_improvement_vs_discount_everyone_pp"] = [0.0, roi_improvement]
    roi.to_csv(output_dir / "roi_comparison.csv", index=False)

    segments = (
        holdout.groupby("predicted_segment", as_index=False)
        .agg(
            customers=("customer_id", "size"),
            avg_control_probability=("p_control_estimate", "mean"),
            avg_treatment_probability=("p_treatment_estimate", "mean"),
            avg_predicted_uplift=("uplift_estimate", "mean"),
        )
    )
    segments.to_csv(output_dir / "segment_summary.csv", index=False)
    model_metrics = pd.DataFrame(
        [
            ("control_model_holdout_auc", roc_auc_score(
                holdout.loc[holdout["treatment"].eq(0), "converted"],
                holdout.loc[holdout["treatment"].eq(0), "p_control_estimate"],
            )),
            ("treatment_model_holdout_auc", roc_auc_score(
                holdout.loc[holdout["treatment"].eq(1), "converted"],
                holdout.loc[holdout["treatment"].eq(1), "p_treatment_estimate"],
            )),
            ("persuadable_uplift_threshold", PERSUADABLE_UPLIFT_THRESHOLD),
            ("margin_per_incremental_conversion", MARGIN_PER_CONVERSION),
            ("discount_cost_per_targeted_customer", DISCOUNT_COST),
            ("roi_improvement_percentage_points", roi_improvement),
        ],
        columns=["metric", "value"],
    )
    model_metrics.to_csv(output_dir / "uplift_metrics.csv", index=False)

    ranked = holdout.sort_values("uplift_estimate", ascending=False).reset_index(drop=True)
    ranked["targeted_share"] = (np.arange(len(ranked)) + 1) / len(ranked)
    ranked["cumulative_expected_incremental_conversions"] = (
        ranked["p_treatment_truth"] - ranked["p_control_truth"]
    ).cumsum()
    random_line = ranked["targeted_share"] * (
        ranked["p_treatment_truth"] - ranked["p_control_truth"]
    ).sum()
    figure, axis = plt.subplots(figsize=(8, 4.8))
    axis.plot(
        ranked["targeted_share"] * 100,
        ranked["cumulative_expected_incremental_conversions"],
        color="#157347",
        label="T-learner ranked policy",
    )
    axis.plot(ranked["targeted_share"] * 100, random_line, "--", color="#64748b", label="Random targeting")
    axis.set(title="Cumulative expected conversions by targeting depth", xlabel="Share of holdout targeted (%)", ylabel="Expected incremental conversions")
    axis.legend(frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "uplift_curve.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.bar(
        ["Discount\neveryone", "Target\npersuadables"],
        roi["roi_pct"],
        color=["#b45309", "#157347"],
    )
    axis.axhline(0, color="#64748b", linewidth=1)
    axis.set(title=f"Expected ROI: targeting lift of {roi_improvement:.1f} percentage points", ylabel="Net incremental profit / discount cost (%)")
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "roi_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    joblib.dump(
        {
            "control_model": control_model,
            "treatment_model": treatment_model,
            "features": FEATURES,
            "numeric": NUMERIC,
            "categorical": CATEGORICAL,
            "uplift_threshold": PERSUADABLE_UPLIFT_THRESHOLD,
            "margin_per_conversion": MARGIN_PER_CONVERSION,
            "discount_cost": DISCOUNT_COST,
        },
        output_dir / "uplift_models.joblib",
    )
    print(roi.to_string(index=False))
    print(segments.to_string(index=False))


if __name__ == "__main__":
    main()
