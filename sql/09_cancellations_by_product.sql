-- BQ-4: Are returns concentrated in particular products?
-- Window functions: RANK, share and cumulative share of returned value.
WITH returned AS (
    SELECT stock_code,
           max(description)      AS description,
           sum(units_returned)   AS units_returned,
           sum(returned_value)   AS returned_value
    FROM return_lines
    GROUP BY stock_code
),
sold AS (
    SELECT stock_code, sum(quantity) AS units_sold
    FROM sales_lines
    GROUP BY stock_code
)
SELECT
    rank() OVER (ORDER BY r.returned_value DESC) AS rank,
    r.stock_code,
    r.description,
    r.units_returned,
    round(r.returned_value, 2) AS returned_value,
    round(100.0 * r.returned_value / sum(r.returned_value) OVER (), 2) AS share_pct,
    round(100.0 * sum(r.returned_value) OVER (ORDER BY r.returned_value DESC)
          / sum(r.returned_value) OVER (), 1) AS cumulative_share_pct,
    round(100.0 * r.units_returned / nullif(s.units_sold, 0), 1) AS return_rate_pct
FROM returned AS r
LEFT JOIN sold AS s ON s.stock_code = r.stock_code
ORDER BY r.returned_value DESC
LIMIT 20;
