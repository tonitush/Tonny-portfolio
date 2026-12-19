# Recommendation to the customer success lead

Prioritize a small, measurable retention pilot for **Monthly** customers, whose historical churn rate in this synthetic sample is 48.1%. Flag customers with repeated recent support tickets for proactive service recovery, then compare retained revenue and contact cost against a randomized holdout before scaling.

The logistic model ranks held-out churn risk with ROC AUC 0.76; it is a triage aid, not a causal explanation or an automatic cancellation rule. A 0.5 classification threshold favors finding more at-risk customers, which can create costly false alarms. Set the outreach threshold using campaign capacity and expected customer lifetime value, and monitor precision, recall, and outcomes by contract type.

**Trade-off:** broader outreach may save more customers but increases service workload and discount leakage. Start with service fixes rather than blanket discounts; test any incentive separately and stop if incremental retained margin does not cover offer and contact costs.
