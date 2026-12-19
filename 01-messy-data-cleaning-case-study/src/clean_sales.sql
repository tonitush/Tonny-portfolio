DROP TABLE IF EXISTS cleaned_sales;

CREATE TABLE cleaned_sales AS
WITH normalized AS (
    SELECT
        transaction_id,
        customer_id,
        order_date,
        CASE
            WHEN LOWER(TRIM(category)) = 'electronics' THEN 'Electronics'
            WHEN LOWER(TRIM(category)) = 'home' THEN 'Home'
            WHEN LOWER(TRIM(category)) = 'beauty' THEN 'Beauty'
            WHEN LOWER(TRIM(category)) = 'sports' THEN 'Sports'
            ELSE 'Unclassified'
        END AS category,
        CAST(COALESCE(quantity, (SELECT ROUND(AVG(quantity)) FROM staged_sales)) AS INTEGER) AS quantity,
        ROUND(COALESCE(unit_price, (SELECT AVG(unit_price) FROM staged_sales)), 2) AS unit_price,
        ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY rowid) AS row_number
    FROM staged_sales
    WHERE order_date IS NOT NULL
)
SELECT transaction_id, customer_id, order_date, category, quantity, unit_price
FROM normalized
WHERE row_number = 1;
