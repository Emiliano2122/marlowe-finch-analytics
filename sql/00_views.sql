-- Analytical views (R-07). Re-runnable: CREATE OR REPLACE.
--
-- Definitions used by every query in this folder:
--   * A "sale line" is a product line on a non-cancelled invoice that is not
--     a stock adjustment and not a free item. Revenue = quantity * unit_price.
--   * A "return line" is a product line on a cancellation invoice (invoice
--     number starting with "C"). Returned value is shown as a positive number.
--   * Fees, postage and manual lines (is_product = false) are excluded from both.

CREATE OR REPLACE VIEW sales_lines AS
SELECT
    l.line_id,
    l.invoice_no,
    i.customer_id,
    i.invoice_date,
    i.country,
    l.stock_code,
    p.description,
    l.quantity,
    l.unit_price,
    l.quantity * l.unit_price AS line_total
FROM invoice_lines AS l
JOIN invoices AS i ON i.invoice_no = l.invoice_no
JOIN products AS p ON p.stock_code = l.stock_code
WHERE NOT i.is_cancellation
  AND NOT l.is_adjustment
  AND NOT l.is_free_item
  AND p.is_product;

CREATE OR REPLACE VIEW return_lines AS
SELECT
    l.line_id,
    l.invoice_no,
    i.customer_id,
    i.invoice_date,
    i.country,
    l.stock_code,
    p.description,
    -l.quantity AS units_returned,
    l.unit_price,
    -l.quantity * l.unit_price AS returned_value
FROM invoice_lines AS l
JOIN invoices AS i ON i.invoice_no = l.invoice_no
JOIN products AS p ON p.stock_code = l.stock_code
WHERE i.is_cancellation
  AND p.is_product;
