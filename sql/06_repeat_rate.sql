-- BQ-3: What share of customers come back to buy again?
-- Repeat customer = a customer with 2 or more distinct sales invoices.
WITH orders AS (
    SELECT customer_id, count(DISTINCT invoice_no) AS n_orders
    FROM sales_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    count(*)                                          AS customers,
    count(*) FILTER (WHERE n_orders > 1)              AS repeat_customers,
    round(100.0 * count(*) FILTER (WHERE n_orders > 1) / count(*), 1)
                                                      AS repeat_rate_pct,
    round(avg(n_orders), 2)                           AS avg_orders_per_customer
FROM orders;
