# Data dictionary

Source: Online Retail II (UCI Machine Learning Repository, CC BY 4.0), two sheets,
1 December 2009 to 9 December 2011, 1,067,371 rows. Attribution is in the README.

## 1. From the raw file to the staged files

| Raw column (Excel) | Staged column | Type | Notes |
|---|---|---|---|
| Invoice | `invoice` | text | Read as text. A leading "C" marks a cancellation |
| StockCode | `stock_code` | text | Read as text. Contains letters, e.g. `85123A`, `POST` |
| Description | `description` | text | Read as text because some values are numbers |
| Quantity | `quantity` | integer | Negative for cancellations and adjustments |
| InvoiceDate | `invoice_date` | timestamp | |
| Price | `price` | decimal | Unit price in GBP |
| Customer ID | `customer_id` | nullable integer | Missing for 243,007 rows |
| Country | `country` | text | |

### Columns added by `clean`

| Column | Type | Rule |
|---|---|---|
| `is_cancellation` | boolean | `invoice` starts with "C" |
| `is_adjustment` | boolean | `quantity < 0` and not a cancellation |
| `is_free_item` | boolean | `price = 0` and `quantity > 0` |
| `is_product` | boolean | `stock_code` is not in `NON_PRODUCT_CODES` (see `clean.py`) |

`NON_PRODUCT_CODES` holds postage, fees and manual lines (`POST`, `D`, `DOT`, `M`,
`BANK CHARGES`, `CRUK`, `AMAZONFEE`) and sample, test and adjustment codes
(`S`, `B`, `ADJUST`, `ADJUST2`, `TEST001`, `TEST002`, `PADS`). The comparison ignores case.

### Cleaning rules

| # | Rule | Treatment |
|---|---|---|
| 1 | Exact duplicate rows | Removed (34,335 rows) |
| 2 | Negative price | Removed (5 rows, bad-debt adjustments) |
| 3 | Cancellation invoices | Kept, `is_cancellation = true` |
| 4 | Negative quantity without "C" | Kept, `is_adjustment = true` |
| 5 | Zero price, positive quantity | Kept, `is_free_item = true` |
| 6 | Non-product stock codes | Kept, `is_product = false` |
| 7 | Missing customer id | Kept, `customer_id` is NULL |

Rows after rules 1 and 2: 1,033,031.

## 2. Database tables

### `customers`

| Column | Type | Constraints | Source and rule |
|---|---|---|---|
| `customer_id` | integer | primary key | `Customer ID`; rows without an id are not stored here |
| `country` | text | not null | Country of the customer's most recent invoice |

### `products`

| Column | Type | Constraints | Source and rule |
|---|---|---|---|
| `stock_code` | text | primary key | `StockCode` |
| `description` | text | | Most frequent non-empty `Description` for that code |
| `is_product` | boolean | not null, default true | `is_product` from cleaning |

### `invoices`

| Column | Type | Constraints | Source and rule |
|---|---|---|---|
| `invoice_no` | text | primary key | `Invoice` |
| `customer_id` | integer | foreign key to `customers`, nullable | `Customer ID`; NULL for guest sales |
| `invoice_date` | timestamp | not null | `InvoiceDate` of the first line of the invoice |
| `country` | text | not null | `Country` |
| `is_cancellation` | boolean | not null, default false | `is_cancellation` from cleaning |

### `invoice_lines`

| Column | Type | Constraints | Source and rule |
|---|---|---|---|
| `line_id` | bigserial | primary key | Generated |
| `invoice_no` | text | not null, foreign key to `invoices` | `Invoice` |
| `line_seq` | integer | not null, unique with `invoice_no` | Position of the line within its invoice, starting at 1 |
| `stock_code` | text | not null, foreign key to `products` | `StockCode` |
| `quantity` | integer | not null | `Quantity` |
| `unit_price` | numeric(10,2) | not null, check `>= 0` | `Price` |
| `is_adjustment` | boolean | not null, default false | From cleaning |
| `is_free_item` | boolean | not null, default false | From cleaning |

Indexes: `idx_invoices_customer`, `idx_invoices_date`, `idx_lines_stock_code`
(see `docs/performance.md`).

## 3. Views (`sql/00_views.sql`)

| View | Contains | Extra columns |
|---|---|---|
| `sales_lines` | Product lines on non-cancelled invoices, excluding adjustments and free items | `line_total = quantity * unit_price` |
| `return_lines` | Product lines on cancellation invoices | `units_returned`, `returned_value` (both positive) |

Revenue means `sum(line_total)` over `sales_lines`. Net revenue means sales minus returned
value. Postage, fees and other non-product lines are excluded from both views.
