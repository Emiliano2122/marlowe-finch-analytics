-- Schema for the Marlowe & Finch analytics database (R-04).
-- Idempotent: safe to run more than once.

CREATE TABLE IF NOT EXISTS customers (
    customer_id integer PRIMARY KEY,
    country     text NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    stock_code  text PRIMARY KEY,
    description text,
    is_product  boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_no      text PRIMARY KEY,
    customer_id     integer REFERENCES customers (customer_id),
    invoice_date    timestamp NOT NULL,
    country         text NOT NULL,
    is_cancellation boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS invoice_lines (
    line_id       bigserial PRIMARY KEY,
    invoice_no    text    NOT NULL REFERENCES invoices (invoice_no),
    line_seq      integer NOT NULL,
    stock_code    text    NOT NULL REFERENCES products (stock_code),
    quantity      integer NOT NULL,
    unit_price    numeric(10, 2) NOT NULL CHECK (unit_price >= 0),
    is_adjustment boolean NOT NULL DEFAULT false,
    is_free_item  boolean NOT NULL DEFAULT false,
    UNIQUE (invoice_no, line_seq)
);

CREATE INDEX IF NOT EXISTS idx_invoices_customer ON invoices (customer_id);
CREATE INDEX IF NOT EXISTS idx_invoices_date ON invoices (invoice_date);
CREATE INDEX IF NOT EXISTS idx_lines_stock_code ON invoice_lines (stock_code);
