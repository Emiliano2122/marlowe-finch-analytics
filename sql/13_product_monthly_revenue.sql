-- Drill-down: monthly revenue of one product.
-- Selective filter (one stock code), used for the index decision (R-06).
SELECT
    date_trunc('month', invoice_date)::date AS month,
    sum(quantity)                           AS units,
    round(sum(line_total), 2)               AS revenue
FROM sales_lines
WHERE stock_code = '85123A'
GROUP BY 1
ORDER BY 1;
