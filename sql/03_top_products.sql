-- BQ-1: Which products drive revenue?
-- Window functions: RANK, share of total and cumulative share (Pareto view).
WITH by_product AS (
    SELECT
        stock_code,
        max(description) AS description,
        sum(quantity)    AS units,
        sum(line_total)  AS revenue
    FROM sales_lines
    GROUP BY stock_code
)
SELECT
    rank() OVER (ORDER BY revenue DESC) AS rank,
    stock_code,
    description,
    units,
    round(revenue, 2) AS revenue,
    round(100.0 * revenue / sum(revenue) OVER (), 2) AS share_pct,
    round(100.0 * sum(revenue) OVER (ORDER BY revenue DESC)
          / sum(revenue) OVER (), 1)                 AS cumulative_share_pct
FROM by_product
ORDER BY revenue DESC
LIMIT 20;
