DROP TABLE IF EXISTS cohort_retention;

CREATE TABLE cohort_retention AS
SELECT
    variant,
    cohort_month,
    month_index,
    COUNT(DISTINCT user_id) AS cohort_users,
    SUM(is_active) AS active_users,
    ROUND(100.0 * SUM(is_active) / COUNT(DISTINCT user_id), 2) AS retention_pct
FROM user_activity
GROUP BY variant, cohort_month, month_index;
