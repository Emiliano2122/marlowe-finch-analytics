-- BQ-4: How significant are cancellations and returns?
-- Monthly returned value against sales value, plus the overall rate
-- (window function over all months).
WITH sales AS (
    SELECT date_trunc('month', invoice_date)::date AS month,
           sum(line_total) AS sales_value
    FROM sales_lines
    GROUP BY 1
),
returns AS (
    SELECT date_trunc('month', invoice_date)::date AS month,
           sum(returned_value)        AS returned_value,
           count(DISTINCT invoice_no) AS cancel_invoices
    FROM return_lines
    GROUP BY 1
)
SELECT
    s.month,
    round(s.sales_value, 2)                       AS sales_value,
    round(coalesce(r.returned_value, 0), 2)       AS returned_value,
    coalesce(r.cancel_invoices, 0)                AS cancel_invoices,
    round(100.0 * coalesce(r.returned_value, 0) / s.sales_value, 1) AS returned_pct,
    round(100.0 * sum(coalesce(r.returned_value, 0)) OVER ()
          / sum(s.sales_value) OVER (), 1)        AS overall_returned_pct
FROM sales AS s
LEFT JOIN returns AS r USING (month)
ORDER BY s.month;
