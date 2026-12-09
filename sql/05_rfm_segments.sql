-- BQ-2: Customer segments using RFM (recency, frequency, monetary).
-- Reference date = day after the last invoice in the data.
-- Window function: NTILE(5) scores each dimension from 1 (worst) to 5 (best).
WITH ref AS (
    SELECT max(invoice_date)::date + 1 AS today FROM invoices
),
rfm AS (
    SELECT
        s.customer_id,
        ref.today - max(s.invoice_date)::date AS recency_days,
        count(DISTINCT s.invoice_no)          AS frequency,
        sum(s.line_total)                     AS monetary
    FROM sales_lines AS s
    CROSS JOIN ref
    WHERE s.customer_id IS NOT NULL
    GROUP BY s.customer_id, ref.today
),
scored AS (
    SELECT
        *,
        ntile(5) OVER (ORDER BY recency_days DESC) AS r_score,
        ntile(5) OVER (ORDER BY frequency)         AS f_score,
        ntile(5) OVER (ORDER BY monetary)          AS m_score
    FROM rfm
),
segmented AS (
    SELECT
        *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3                  THEN 'Loyal'
            WHEN r_score <= 2 AND f_score >= 3                  THEN 'At risk'
            WHEN r_score >= 4 AND f_score <= 2                  THEN 'New or promising'
            ELSE 'Others'
        END AS segment
    FROM scored
)
SELECT
    segment,
    count(*)                          AS customers,
    round(sum(monetary), 2)           AS revenue,
    round(100.0 * sum(monetary) / sum(sum(monetary)) OVER (), 1) AS revenue_share_pct,
    round(avg(recency_days), 0)       AS avg_recency_days,
    round(avg(frequency), 1)          AS avg_orders
FROM segmented
GROUP BY segment
ORDER BY sum(monetary) DESC;
