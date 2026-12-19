"""Generate a randomized onboarding experiment and analyze cohorts and conversion."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from statsmodels.stats.proportion import proportions_ztest


ROOT = Path(__file__).resolve().parents[1]
SEED = 404


def generate_experiment() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    size = 4000
    start = pd.Timestamp("2025-01-01")
    signups = start + pd.to_timedelta(rng.integers(0, 181, size=size), unit="D")
    users = pd.DataFrame(
        {
            "user_id": [f"U{index + 1:05d}" for index in range(size)],
            "signup_date": signups,
            "acquisition_channel": rng.choice(["Search", "Social", "Referral", "Email"], size=size, p=[0.35, 0.3, 0.2, 0.15]),
            "variant": rng.choice(["Control", "Treatment"], size=size),
        }
    )
    treatment = users["variant"].eq("Treatment")
    probabilities = np.where(treatment, 0.135, 0.105)
    users["converted_30d"] = rng.binomial(1, probabilities)
    users["revenue_30d_ugx"] = np.where(users["converted_30d"].eq(1), rng.gamma(2.4, 42000, size=size).round(0), 0)
    users["cohort_month"] = users["signup_date"].dt.to_period("M").astype(str)

    activity_rows = []
    for user in users.itertuples(index=False):
        cohort_start = pd.Period(user.cohort_month, freq="M")
        max_month = min(6, (pd.Period("2025-12", freq="M") - cohort_start).n)
        for month_index in range(max_month + 1):
            probability = 1.0 if month_index == 0 else 0.72 * (0.77 ** (month_index - 1))
            activity_rows.append(
                {
                    "user_id": user.user_id,
                    "variant": user.variant,
                    "cohort_month": user.cohort_month,
                    "month_index": month_index,
                    "is_active": int(rng.random() < probability),
                }
            )
    activity = pd.DataFrame(activity_rows)
    return users, activity


def main() -> None:
    data_dir = ROOT / "data"
    output_dir = ROOT / "outputs"
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    users, activity = generate_experiment()
    users.to_csv(data_dir / "experiment_users.csv", index=False, date_format="%Y-%m-%d")
    activity.to_csv(data_dir / "user_monthly_activity.csv", index=False)

    with sqlite3.connect(":memory:") as connection:
        activity.to_sql("user_activity", connection, index=False)
        connection.executescript((ROOT / "src" / "cohort_retention.sql").read_text(encoding="utf-8"))
        retention = pd.read_sql_query("SELECT * FROM cohort_retention ORDER BY cohort_month, month_index", connection)
    retention.to_csv(output_dir / "cohort_retention.csv", index=False)

    groups = users.groupby("variant")["converted_30d"].agg(["sum", "count"])
    ordered_groups = groups.reindex(["Treatment", "Control"])
    counts = ordered_groups["sum"].astype(int).to_numpy()
    sample_sizes = ordered_groups["count"].astype(int).to_numpy()
    z_stat, p_value = proportions_ztest(count=counts, nobs=sample_sizes, alternative="two-sided")
    chi2, chi2_p, _, _ = chi2_contingency(
        np.array([[counts[0], sample_sizes[0] - counts[0]], [counts[1], sample_sizes[1] - counts[1]]]),
        correction=False,
    )
    rates = groups["sum"] / groups["count"]
    difference = rates["Treatment"] - rates["Control"]
    se = np.sqrt(
        rates["Treatment"] * (1 - rates["Treatment"]) / groups.loc["Treatment", "count"]
        + rates["Control"] * (1 - rates["Control"]) / groups.loc["Control", "count"]
    )
    results = pd.DataFrame(
        [
            {"metric": "control_conversion_rate", "value": rates["Control"]},
            {"metric": "treatment_conversion_rate", "value": rates["Treatment"]},
            {"metric": "absolute_lift_percentage_points", "value": difference * 100},
            {"metric": "relative_lift_percent", "value": difference / rates["Control"] * 100},
            {"metric": "difference_ci_95_low_percentage_points", "value": (difference - 1.96 * se) * 100},
            {"metric": "difference_ci_95_high_percentage_points", "value": (difference + 1.96 * se) * 100},
            {"metric": "two_sided_proportion_z_test_p_value", "value": p_value},
            {"metric": "z_statistic", "value": z_stat},
            {"metric": "chi_square_statistic", "value": chi2},
            {"metric": "chi_square_p_value", "value": chi2_p},
        ]
    )
    results.to_csv(output_dir / "ab_test_results.csv", index=False)

    cohort_mean = retention.groupby(["variant", "month_index"], as_index=False)["retention_pct"].mean()
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    for variant, color in [("Control", "#64748b"), ("Treatment", "#16803c")]:
        variant_curve = cohort_mean[cohort_mean["variant"].eq(variant)]
        axes[0].plot(
            variant_curve["month_index"],
            variant_curve["retention_pct"],
            marker="o",
            color=color,
            label=variant,
        )
    axes[0].set(title="Average cohort retention by variant", xlabel="Months since signup", ylabel="Active users (%)", ylim=(0, 100))
    axes[0].legend(frameon=False)
    axes[1].bar(["Control", "Treatment"], [rates["Control"] * 100, rates["Treatment"] * 100], color=["#64748b", "#16803c"])
    axes[1].set(title="30-day conversion by variant", ylabel="Conversion (%)")
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "retention_and_experiment.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
