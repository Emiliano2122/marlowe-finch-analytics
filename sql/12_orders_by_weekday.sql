-- BQ-5: Which weekdays are busiest? (staffing)
-- Window function: share of all invoices. ISO weekday: 1 = Monday.
WITH invoices_by_day AS (
    SELECT
        extract(isodow FROM invoice_date)::int AS iso_weekday,
        count(DISTINCT invoice_no)             AS invoices,
        sum(line_total)                        AS revenue
    FROM sales_lines
    GROUP BY 1
)
SELECT
    iso_weekday,
    (ARRAY['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])[iso_weekday] AS weekday,
    invoices,
    round(revenue, 2)                                  AS revenue,
    round(100.0 * invoices / sum(invoices) OVER (), 1) AS share_of_invoices_pct
FROM invoices_by_day
ORDER BY iso_weekday;
