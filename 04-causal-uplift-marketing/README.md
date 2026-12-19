# 1. Business Problem & Impact First

Which customers should receive a discount when offers have a cost? In the synthetic holdout, targeting the 600 customers (30%) classified as persuadable produced modeled net incremental profit of $11,757.96 and ROI of 163.3%, versus a $16,863.99 loss and -70.3% ROI when discounting all 2,000 customers. That is a 233.6 percentage-point ROI difference under simulator-known potential outcomes, not a result from a real campaign.

## 2. Live App Link

[Launch Interactive App](YOUR_STREAMLIT_URL_HERE)

Adjust a synthetic customer profile to compare estimated conversion with and without the offer and see its predicted segment.

## 3. Data Source & Context

`data/marketing_discount_experiment_messy.csv` contains 8,035 rows and 13 columns: 8,000 seeded synthetic customers plus 35 duplicates. The simulation randomizes customers between discount and control and includes engagement, price sensitivity, promotion fatigue, tenure, annual spend, channel, region, treatment, and conversion. It also stores simulator-generated segment and potential conversion probabilities to generate outcomes and evaluate policies; those truth fields are deliberately excluded from model features. There is no calendar time range.

## 4. Methodology in Plain Language

The pipeline removes duplicate customer IDs, standardizes treatment labels, removes rows without treatment or outcome, median-imputes numeric gaps, and fills categorical gaps with the most common value. It trains one random-forest conversion model on control customers and another on treated customers, then subtracts their predicted probabilities to estimate individual uplift. A predicted uplift of at least 0.12 defines "persuadable"; negative uplift and high baseline conversion define "sleeping dogs" and "sure things." Holdout AUC is 0.774 for control and 0.818 for treatment.

Policy comparison assumes $100 contribution per incremental conversion and a $12 cost per discount. Expected profit is calculated from simulator-known potential conversion probabilities on the holdout, rather than from model predictions; this makes the example's ROI measurable but unusually favorable compared with real deployment data. The T-learner model does not know those hidden probabilities when assigning customer segments.

To reproduce the data and outputs, run `python data/generate_experiment.py` followed by `python src/train_uplift.py` from this folder. Then start the app with `streamlit run app.py`.

## 5. Visuals

![Cumulative expected conversions by share of customers targeted](outputs/uplift_curve.png)

![Expected ROI for blanket and persuadable-only discount policies](outputs/roi_comparison.png)

## 6. Actionable Recommendation & Trade-offs

Do not roll out broad discounts based on this simulation. In a real randomized campaign, estimate incremental outcomes with a holdout, validate segment stability, and include discount funding, margin, and customer behavior costs before selecting a targeting threshold. The apparent ROI advantage depends on the synthetic treatment effects, the $100 margin, $12 offer cost, and the holdout's known counterfactual probabilities; real customers have only one observed outcome.
