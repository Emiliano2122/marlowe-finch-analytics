-- BQ-1: How has revenue evolved month by month?
-- CTE + window function (LAG) for month-over-month growth.
WITH monthly AS (
    SELECT
        date_trunc('month', invoice_date)::date AS month,
        sum(line_total)                         AS revenue,
        count(DISTINCT invoice_no)              AS invoices
    FROM sales_lines
    GROUP BY 1
)
SELECT
    month,
    round(revenue, 2) AS revenue,
    invoices,
    round(100.0 * (revenue - lag(revenue) OVER w) / lag(revenue) OVER w, 1)
        AS mom_growth_pct
FROM monthly
WINDOW w AS (ORDER BY month)
ORDER BY month;
