# 1. Business Question First: Does the new onboarding experience improve 30-day conversion without weakening retention?

## 2. Short Summary

Four thousand synthetic users are randomly assigned to control or treatment, and their activity is recorded by month since signup. A two-sided proportion test checks 30-day conversion while a SQL cohort table and retention curve show how engagement changes over time.

## 3. Live Links

- [View experiment and retention results](outputs/ab_test_results.csv)
- [View the retention and conversion chart](outputs/retention_and_experiment.png)
- [Published experiment chart on GitHub Pages](https://tonitush.github.io/Tonny-portfolio/04-cohort-retention-ab-test/outputs/retention_and_experiment.png)

## 4. Data Source Context

`data/experiment_users.csv` contains 4,000 generated users signed up between 1 January and 30 June 2025, with user ID, signup date, acquisition channel, randomized variant, 30-day conversion, 30-day revenue, and signup cohort. `data/user_monthly_activity.csv` contains 28,000 observed user-month rows and five columns (user ID, variant, cohort month, month index, and activity flag); follow-up runs through December 2025. No real product users are represented.

## 5. Documented Cleaning Decisions

The generated signup date determines the cohort month and the user’s maximum follow-up. Month zero is the signup month; later activity is recorded as a binary indicator by assigned variant, and months beyond the observed follow-up are not fabricated. Conversion is a 30-day binary outcome; non-converters have zero recorded 30-day revenue in this simulation.

## 6. Methodology in Plain Language

**Hypothesis:** the revised onboarding experience increases 30-day conversion compared with the current flow.

The conversion metric is chosen because the onboarding change is intended to help new users complete the first key action. The assignment is randomized, and the two-sided `statsmodels` proportion z-test compares conversion rates without assuming the treatment must win; a SciPy chi-square test provides a second check. The reported difference and approximate 95% confidence interval show the practical size and uncertainty, not just a p-value. SQL groups active users by variant, signup cohort, and month index; Python plots average retention curves by variant.

Run `python 04-cohort-retention-ab-test/src/analyze_experiment.py` from the repository root to regenerate the data, execute `src/cohort_retention.sql`, and write the SQL cohort table and A/B test results.

## 7. Standalone Visuals

![Monthly retention curve and 30-day conversion by variant](outputs/retention_and_experiment.png)

## 8. Actionable Recommendation

Treatment conversion was 13.27% versus 10.64% for control: a 2.63 percentage-point lift (95% interval: 0.62–4.64 points; two-sided p=0.010). Month-one retention was 70.3% for treatment and 73.5% for control; this descriptive difference is not statistically tested. Do not launch broadly yet: continue a limited randomized rollout with a 10% control holdout for another month, investigate the weaker treatment retention, and expand only if the conversion gain persists without lower retention or revenue per assigned user. The sample and results are synthetic.

## 9. Last Updated Date

Last updated: 19 December 2026.
