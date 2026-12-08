-- BQ-2: Who are our best customers?
-- Best = highest NET revenue (sales minus returns). Ranking by gross sales
-- would reward customers whose large orders were later fully cancelled.
-- Customers without an id are excluded.
-- Window functions: RANK and cumulative share of net revenue.
WITH sales AS (
    SELECT
        customer_id,
        sum(line_total)            AS sales_value,
        count(DISTINCT invoice_no) AS orders,
        min(invoice_date)::date    AS first_order,
        max(invoice_date)::date    AS last_order
    FROM sales_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
returns AS (
    SELECT customer_id, sum(returned_value) AS returned_value
    FROM return_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
net AS (
    SELECT
        s.customer_id,
        s.orders,
        s.first_order,
        s.last_order,
        s.sales_value,
        coalesce(r.returned_value, 0)                 AS returned_value,
        s.sales_value - coalesce(r.returned_value, 0) AS net_revenue
    FROM sales AS s
    LEFT JOIN returns AS r ON r.customer_id = s.customer_id
)
SELECT
    rank() OVER (ORDER BY n.net_revenue DESC) AS rank,
    n.customer_id,
    c.country,
    n.orders,
    round(n.sales_value, 2)                   AS sales_value,
    round(n.returned_value, 2)                AS returned_value,
    round(n.net_revenue, 2)                   AS net_revenue,
    round(n.sales_value / n.orders, 2)        AS avg_order_value,
    n.first_order,
    n.last_order,
    round(100.0 * sum(n.net_revenue) OVER (ORDER BY n.net_revenue DESC)
          / sum(n.net_revenue) OVER (), 1)    AS cumulative_share_pct
FROM net AS n
JOIN customers AS c ON c.customer_id = n.customer_id
ORDER BY n.net_revenue DESC
LIMIT 20;
