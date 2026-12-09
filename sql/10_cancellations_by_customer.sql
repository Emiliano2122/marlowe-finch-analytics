-- BQ-4: Are returns concentrated in particular customers?
-- Window functions: RANK and cumulative share of returned value.
WITH returned AS (
    SELECT customer_id,
           sum(returned_value)        AS returned_value,
           count(DISTINCT invoice_no) AS cancel_invoices
    FROM return_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
bought AS (
    SELECT customer_id, sum(line_total) AS sales_value
    FROM sales_lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    rank() OVER (ORDER BY r.returned_value DESC) AS rank,
    r.customer_id,
    r.cancel_invoices,
    round(r.returned_value, 2)             AS returned_value,
    round(coalesce(b.sales_value, 0), 2)   AS sales_value,
    round(100.0 * r.returned_value / nullif(b.sales_value, 0), 1) AS returned_pct_of_sales,
    round(100.0 * sum(r.returned_value) OVER (ORDER BY r.returned_value DESC)
          / sum(r.returned_value) OVER (), 1) AS cumulative_share_pct
FROM returned AS r
LEFT JOIN bought AS b ON b.customer_id = r.customer_id
ORDER BY r.returned_value DESC
LIMIT 20;
