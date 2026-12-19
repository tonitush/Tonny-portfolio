# 1. Business Question First: Can the sales team trust this order export enough to report category performance?

## 2. Short Summary

The sample contains mixed date formats, inconsistent category labels, missing values, and repeated transaction IDs. Python profiles and stages the data; SQLite applies the documented cleanup rules and produces an auditable quality comparison.

## 3. Live Links

- [View the before-and-after quality report](outputs/data_quality_before_after.csv)
- [View the quality chart](outputs/data_quality_before_after.png)
- [Published portfolio landing page](https://tonitush.github.io/Tonny-portfolio/#projects)

## 4. Data Source Context

`data/raw_sales.csv` is a deterministic synthetic export with 520 rows (500 generated orders plus 20 repeated rows) and six columns: transaction ID, customer ID, order date, category, quantity, and unit price. Dates span 1 January–30 June 2025. No real customer or transaction data is included.

## 5. Documented Cleaning Decisions

Dates are parsed from the included year-first, month-first, and day-month-name formats; rows with an unparseable or missing date are excluded because they cannot be assigned to a reporting period. Repeated transaction IDs keep the first occurrence. Category labels are trimmed and standardized; missing or unrecognized values become `Unclassified`. Missing quantity and unit price values are replaced with their respective dataset medians. These choices preserve usable orders without inventing dates or silently dropping unknown categories.

## 6. Methodology in Plain Language

Run `python 01-messy-data-cleaning-case-study/src/clean_sales.py` from the repository root. The script generates the raw CSV, reports row count, null-cell percentage, and duplicate transaction IDs, then stages the records in SQLite. `src/clean_sales.sql` creates the cleaned table, which is saved as `outputs/cleaned_sales.csv`; the Python report compares both stages.

## 7. Standalone Visuals

![Order export quality before and after cleaning](outputs/data_quality_before_after.png)

The exact row counts, null percentages, and duplicate counts are in [the generated quality table](outputs/data_quality_before_after.csv).

## 8. Actionable Recommendation

Use the cleaned table for category reporting only after the data owner confirms that transaction ID is the correct uniqueness key and approves the median-imputation policy. Monitor missing dates separately; do not infer their sales period.

## 9. Last Updated Date

Last updated: 19 December 2026.
