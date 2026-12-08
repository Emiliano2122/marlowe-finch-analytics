-- BQ-2: Who are our best customers?
-- Best = highest revenue (customers without an id are excluded).
-- Window functions: RANK and cumulative share of customer revenue.
WITH by_customer AS (
    SELECT
        customer_id,
        sum(line_total)             AS revenue,
        count(DISTINCT invoice_no)  AS orders,
        min(invoice_date)::date     AS first_order,
        max(invoice_date)::date     AS last_order
    FROM sales_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    rank() OVER (ORDER BY b.revenue DESC) AS rank,
    b.customer_id,
    c.country,
    b.orders,
    round(b.revenue, 2)                   AS revenue,
    round(b.revenue / b.orders, 2)        AS avg_order_value,
    b.first_order,
    b.last_order,
    round(100.0 * sum(b.revenue) OVER (ORDER BY b.revenue DESC)
          / sum(b.revenue) OVER (), 1)    AS cumulative_share_pct
FROM by_customer AS b
JOIN customers AS c ON c.customer_id = b.customer_id
ORDER BY b.revenue DESC
LIMIT 20;
