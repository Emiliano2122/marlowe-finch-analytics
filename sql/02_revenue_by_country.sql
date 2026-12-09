-- BQ-1: Which countries drive revenue?
-- Window functions: RANK, share of total and cumulative share.
WITH by_country AS (
    SELECT
        country,
        sum(line_total)            AS revenue,
        count(DISTINCT customer_id) AS customers,
        count(DISTINCT invoice_no)  AS invoices
    FROM sales_lines
    GROUP BY country
)
SELECT
    rank() OVER (ORDER BY revenue DESC) AS rank,
    country,
    round(revenue, 2)                   AS revenue,
    customers,
    invoices,
    round(100.0 * revenue / sum(revenue) OVER (), 1) AS share_pct,
    round(100.0 * sum(revenue) OVER (ORDER BY revenue DESC)
          / sum(revenue) OVER (), 1)                 AS cumulative_share_pct
FROM by_country
ORDER BY revenue DESC
LIMIT 15;
