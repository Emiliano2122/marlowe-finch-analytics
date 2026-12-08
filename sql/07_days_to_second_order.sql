-- BQ-3: How soon after their first order do customers buy again?
-- Window function: ROW_NUMBER orders each customer's invoices over time.
-- Note: two invoices on the same day count as 0 days.
WITH orders AS (
    SELECT customer_id, invoice_no, min(invoice_date) AS order_date
    FROM sales_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id, invoice_no
),
numbered AS (
    SELECT
        customer_id,
        order_date,
        row_number() OVER (
            PARTITION BY customer_id ORDER BY order_date, invoice_no
        ) AS order_n
    FROM orders
),
gaps AS (
    SELECT
        f.customer_id,
        s.order_date::date - f.order_date::date AS days_to_second
    FROM numbered AS f
    JOIN numbered AS s
      ON s.customer_id = f.customer_id AND s.order_n = 2
    WHERE f.order_n = 1
)
SELECT
    count(*) AS repeat_customers,
    round(avg(days_to_second), 1) AS avg_days,
    round((percentile_cont(0.25) WITHIN GROUP (ORDER BY days_to_second))::numeric, 1) AS p25_days,
    round((percentile_cont(0.50) WITHIN GROUP (ORDER BY days_to_second))::numeric, 1) AS median_days,
    round((percentile_cont(0.75) WITHIN GROUP (ORDER BY days_to_second))::numeric, 1) AS p75_days,
    round(100.0 * count(*) FILTER (WHERE days_to_second <= 30) / count(*), 1) AS within_30_days_pct,
    round(100.0 * count(*) FILTER (WHERE days_to_second <= 90) / count(*), 1) AS within_90_days_pct
FROM gaps;
