# 1. Business Question First: How can an analyst turn unreliable business data into decisions that improve business performance?

## 2. Short Summary

This portfolio presents five end-to-end analytics projects, from messy operational data to executive dashboards and a tested retention recommendation. The examples use reproducible synthetic business data, with one live Kampala weather feed to show an automated refresh in practice.

## 3. Live Links

- [Project 1 — Messy Data Cleaning](01-messy-data-cleaning-case-study/README.md)
- [Project 2 — Live Data Dashboard](02-live-data-dashboard/README.md)
- [Project 3 — Executive KPI Dashboard](03-executive-kpi-bi-dashboard/README.md)
- [Project 4 — Cohort Retention & A/B Test](04-cohort-retention-ab-test/README.md)
- [Project 5 — End-to-End Churn Case Study](05-end-to-end-business-case-study/README.md)
- [Interactive retail KPI dashboard](03-executive-kpi-bi-dashboard/outputs/dashboard.html)
- [Scheduled weather-data refresh workflow](https://github.com/tonitush/Tonny-portfolio/actions/workflows/update_data.yml)
- [GitHub Pages portfolio site](LINK_HERE) — replace this placeholder after publishing a hosted dashboard.

## 4. Data Source Context

Projects 1, 3, 4, and 5 use generated, seeded sample data rather than real customer records. They cover a 500-row order export with 20 appended duplicate rows (Project 1), 6,000 retail order lines from January 2025 through June 2026 (Project 3), 4,000 experiment users signed up January–June 2025 (Project 4), and a 2,500-customer churn snapshot with 35 appended duplicates (Project 5). Project 2 requests seven days of hourly Kampala forecasts from the free Open-Meteo API; its row count and forecast dates update on each refresh.

## 5. Documented Cleaning Decisions

The cleaning case study normalizes mixed date and category formats, removes repeated transaction IDs, imputes missing quantities and prices with medians, and labels missing categories as Unclassified. The churn case study removes repeated customer IDs, maps contract labels to standard categories, and median-imputes numeric gaps. Other projects retain reproducibly generated records, document derived fields, and do not claim synthetic data as observed business performance.

## 6. Methodology in Plain Language

Project 1 quantifies data quality before and after a SQL-backed cleanup. Project 2 converts a public forecast into hourly rain-risk guidance for delivery scheduling. Project 3 defines executive KPIs and lets viewers move from region to store to product. Project 4 compares randomized conversion outcomes and tracks signup cohorts over time. Project 5 explores customer patterns, tests a held-out logistic churn model, and weighs intervention costs against retained margin.

## 7. Standalone Visuals

**Order data quality**

![Before-and-after order data quality](01-messy-data-cleaning-case-study/outputs/data_quality_before_after.png)

**Retail performance**

![Monthly retail sales](03-executive-kpi-bi-dashboard/outputs/monthly_sales.png)

**Retention and experiment outcomes**

![Retention curve and conversion by experiment variant](04-cohort-retention-ab-test/outputs/retention_and_experiment.png)

**Churn segments**

![Historical churn rate by contract type](05-end-to-end-business-case-study/outputs/churn_by_contract.png)

## 8. Actionable Recommendation

Use the case studies as decision templates, not as evidence about a real company. Start by validating local data definitions and costs, then pilot the relevant intervention with a comparison group and scale only when incremental margin or operating benefit is demonstrated.

## 9. Last Updated Date

Last updated: 19 December 2026.
