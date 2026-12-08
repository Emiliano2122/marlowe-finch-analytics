-- BQ-5: Is there seasonality in revenue?
-- Seasonal index = average revenue of that calendar month / average of all
-- months (100 = typical month). December 2011 is excluded because the data
-- stops on 9 December 2011. Each calendar month then has exactly 2 years.
WITH monthly AS (
    SELECT
        date_trunc('month', invoice_date)::date AS month,
        extract(month FROM invoice_date)::int   AS month_of_year,
        sum(line_total)                         AS revenue
    FROM sales_lines
    WHERE invoice_date < DATE '2011-12-01'
    GROUP BY 1, 2
)
SELECT
    month_of_year,
    to_char(make_date(2000, month_of_year, 1), 'Mon') AS month_name,
    round(avg(revenue), 2)                            AS avg_revenue,
    round(100.0 * avg(revenue) / avg(avg(revenue)) OVER (), 0) AS seasonal_index,
    rank() OVER (ORDER BY avg(revenue) DESC)          AS rank
FROM monthly
GROUP BY month_of_year
ORDER BY month_of_year;
