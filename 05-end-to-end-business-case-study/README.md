# 1. Business Question First: Which customers should a subscription team contact first to reduce churn without overspending on discounts?

## 2. Short Summary

The reproducible sample contains 2,500 synthetic customer records, missing values, inconsistent contract labels, and repeated rows. A logistic regression ranks churn risk on a held-out sample, and the written recommendation balances outreach capacity against false alarms and discount leakage.

## 3. Live Links

- [Read the stakeholder recommendation](outputs/stakeholder_recommendation.md)
- [View churn by contract](outputs/churn_by_contract.png)
- [Published portfolio landing page](https://tonitush.github.io/Tonny-portfolio/#projects)

## 4. Data Source Context

`data/raw_customer_export.csv` is a generated snapshot with 2,535 rows (2,500 customers plus 35 appended duplicate rows) and seven fields: customer ID, tenure, monthly charges, support tickets in the last 90 days, contract type, autopay status, and churn flag. It has no event date or historical time range; all records and results are synthetic.

## 5. Documented Cleaning Decisions

Repeated customer IDs keep the first row. Contract labels such as “month-to-month”, “12 month”, and “24-month” are mapped to consistent categories; missing contract labels become `Unknown`. Missing tenure and monthly charges are median-imputed. The churn label is not imputed, and support-ticket counts are retained as generated. The resulting 2,500-row table is saved to `outputs/clean_customer_data.csv`.

## 6. Methodology in Plain Language

Run `python 05-end-to-end-business-case-study/src/run_case_study.py` from the repository root. The script creates and cleans the sample, compares churn rates by contract, and fits a logistic regression with numeric scaling and one-hot encoding for categories. A stratified 75/25 train/test split keeps the held-out evaluation separate from model fitting. The model reports accuracy, precision, recall, and ROC AUC at a 0.5 threshold, then saves a confusion matrix and stakeholder recommendation.

The model estimates association with churn, not the causal effect of any outreach, service change, or discount. The 0.5 threshold can surface more at-risk customers at the cost of more false alerts; see the recommendation for the operational trade-off.

## 7. Standalone Visuals

![Historical churn rate by contract type](outputs/churn_by_contract.png)

![Held-out churn model confusion matrix](outputs/model_confusion_matrix.png)

## 8. Actionable Recommendation

Pilot proactive service recovery with a limited group of high-risk customers, prioritizing those with recent support issues. Compare the pilot with a holdout on retained gross margin and contact cost before offering discounts broadly. Adjust the alert threshold to fit outreach capacity, and do not use model scores as automatic cancellation or eligibility rules.

## 9. Last Updated Date

Last updated: 19 December 2026.
