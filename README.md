# Which customers should get retention support, how much should each store reorder, and who should receive a discount?

This repository contains five Data Analyst case studies and four synthetic Data Science projects, from data cleaning through interactive dashboards and decision models. In the four new simulations, the churn model captures 43.2% of churners in the highest-risk 20%, inventory optimization reduces modeled one-cycle cost by 73.7%, document retrieval finds the expected passage in 8 of 8 benchmark questions, and targeted discounts improve modeled ROI by 233.6 percentage points versus discounting everyone.

## 1. Business Question First

How can teams use reliable analysis to focus customer retention, product availability, and marketing spend without mistaking a model score for proof of business impact?

## 2. Short Summary

The Data Analyst portfolio demonstrates cleaning, KPI reporting, cohort analysis, live weather context, and an end-to-end business case. The Data Science portfolio adds churn scoring, inventory forecasting, local document retrieval, and causal uplift modeling; all new numerical outcomes are from clearly labeled synthetic data.

## 3. Live Links

### Data Analyst Projects

- [Project 1 — Messy Data Cleaning](01-messy-data-cleaning-case-study/README.md)
- [Project 2 — Live Data Dashboard](02-live-data-dashboard/README.md)
- [Project 3 — Executive KPI Dashboard](03-executive-kpi-bi-dashboard/README.md)
- [Project 4 — Cohort Retention & A/B Test](04-cohort-retention-ab-test/README.md)
- [Project 5 — End-to-End Churn Case Study](05-end-to-end-business-case-study/README.md)
- [Interactive retail KPI dashboard](03-executive-kpi-bi-dashboard/outputs/dashboard.html)
- [Scheduled weather-data refresh workflow](https://github.com/tonitush/Tonny-portfolio/actions/workflows/update_data.yml)
- [Published GitHub Pages portfolio site](https://tonitush.github.io/Tonny-portfolio/)

### Data Science Projects

- [Project 1 — Customer Churn Prediction App](01-customer-churn-prediction-app/README.md) · [01-customer-churn-prediction-app/data/generate_data.py](https://tonny-portfolio-asyypgfsxv5fpoblkqs6zg.streamlit.app/) · [01-customer-churn-prediction-app/app.py](https://tonny-portfolio-x5neyqkbsszwdgenjka4zh.streamlit.app/)
- [Project 2 — Demand Forecasting & Inventory](02-demand-forecasting-inventory/README.md) · [02-demand-forecasting-inventory/app.py](https://tonny-portfolio-clrmrqfafev7p7sthq9bix.streamlit.app/)
- [Project 3 — Document Q&A / RAG Pipeline](03-document-qa-rag-pipeline/README.md) · [Launch Interactive App](YOUR_STREAMLIT_URL_HERE)
- [Project 4 — Causal Inference / Uplift Marketing](04-causal-uplift-marketing/README.md) · [Launch Interactive App](YOUR_STREAMLIT_URL_HERE)

## 4. Data Source Context

The five Data Analyst projects use seeded business examples, with one public Open-Meteo weather feed. The four Data Science datasets are generated and reproducible: a 6,040-row telecom snapshot; 8,802 daily store-product sales rows from 2024-2025 plus a 12-row inventory snapshot; one fictional handbook with eight benchmark questions; and 8,035 randomized discount-experiment rows. The reported Data Science impacts are model or simulator estimates, not observed company results.

## 5. Documented Cleaning Decisions

The Data Analyst projects document transaction deduplication, category/date standardization, missing-value handling, and derived business metrics in their READMEs. The Data Science projects document their own duplicate handling, imputation, label normalization, holdout design, and synthetic assumptions in each project README. Simulator-only potential outcomes are excluded from uplift model features and used only to compute the synthetic policy comparison.

## 6. Methodology in Plain Language

The Data Analyst projects cover SQL and pandas cleanup, weather-based delivery context, interactive retail drill-downs, retention cohorts and A/B testing, and churn analysis. The Data Science projects use a class-weighted XGBoost classifier with SHAP explanations; a time-based random-forest demand forecast with cost-sensitive reorder levels; local TF-IDF passage retrieval; and a two-model T-learner for discount uplift. Each project includes its own reproduction instructions and trade-offs.

## 7. Standalone Visuals

**Data Analyst portfolio**

![Before-and-after order data quality](01-messy-data-cleaning-case-study/outputs/data_quality_before_after.png)

![Monthly retail sales](03-executive-kpi-bi-dashboard/outputs/monthly_sales.png)

![Retention curve and conversion by experiment variant](04-cohort-retention-ab-test/outputs/retention_and_experiment.png)

![Historical churn rate by contract type](05-end-to-end-business-case-study/outputs/churn_by_contract.png)

**Data Science portfolio**

![Churn model ROC and precision-recall curves](01-customer-churn-prediction-app/outputs/roc_pr_curves.png)

![Demand forecast and observed daily sales](02-demand-forecasting-inventory/outputs/forecast_vs_actual.png)

![Top-ranked evidence similarity on the handbook benchmark](03-document-qa-rag-pipeline/outputs/retrieval_quality.png)

![Expected ROI by discount targeting policy](04-causal-uplift-marketing/outputs/roi_comparison.png)

## 8. Actionable Recommendation

Treat these projects as decision templates. Validate definitions, data quality, model performance, and unit economics with real business data; run controlled pilots before acting on predictions; and scale only when incremental customer or operating outcomes are demonstrated.

## 9. Last Updated Date

Last updated: 19 December 2026.
