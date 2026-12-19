# 1. Business Problem & Impact First

Which customers should a subscription team contact before they cancel? In a synthetic holdout of 1,500 customers, the model ranked 43.2% of churners in the highest-risk 20% of accounts, or 2.16 times the capture expected from random selection. This is a prioritization result, not proof that outreach prevents churn.

## 2. Live App Links

- [Live app — `01-customer-churn-prediction-app/data/generate_data.py`](https://tonny-portfolio-asyypgfsxv5fpoblkqs6zg.streamlit.app/)
- [Live app — `01-customer-churn-prediction-app/app.py`](https://tonny-portfolio-x5neyqkbsszwdgenjka4zh.streamlit.app/)

The app lets a recruiter adjust a customer profile and see its estimated churn probability and the model features pushing the score up or down.

## 3. Data Source & Context

`data/telecom_customers_messy.csv` is a seeded synthetic telecom-style snapshot: 6,040 rows, seven columns, and 6,000 unique customer IDs before duplicate cleanup. It has no calendar time range. The model uses tenure, monthly bill, contract type, support tickets in the last 90 days, and autopay status; customer ID is an identifier and `churned` is the target. Churn is deliberately imbalanced, and the sample includes missing fields, inconsistent labels, and 40 duplicate records.

## 4. Methodology in Plain Language

The pipeline keeps the first record per customer, standardizes contract and autopay labels, and fills missing numeric inputs with their medians. It makes a stratified 75/25 train/test split, then fits an XGBoost classifier with a training-derived class weight to account for fewer churners. On the untouched test set, ROC AUC is 0.776 and average precision is 0.596. The ROC and precision-recall chart shows ranking and threshold trade-offs; the SHAP chart summarizes which inputs most influenced model scores. SHAP values explain model scores, not causes of churn.

To reproduce the artifacts, run `python data/generate_data.py` followed by `python src/train_model.py` from this folder. Then start the app with `streamlit run app.py`.

## 5. Visuals

![Churn ROC and precision-recall curves](outputs/roc_pr_curves.png)

![Global SHAP feature importance for churn scores](outputs/shap_feature_importance.png)

## 6. Actionable Recommendation & Trade-offs

Use the score to invite a small, high-risk group into a retention pilot, and keep a randomized comparison group to measure incremental retention and margin. A top-20% risk list can focus limited staff time, but the model may miss churners, flag customers who would stay, or perform differently on real company data. Do not trigger service restrictions or automatic pricing changes from this score.
