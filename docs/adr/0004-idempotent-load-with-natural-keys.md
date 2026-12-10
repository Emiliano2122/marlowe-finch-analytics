# ADR-0004: Idempotent load with natural keys and `ON CONFLICT`

- **Date:** 2026-12-02 (recorded 2026-12-09)
- **Status:** Accepted

## Context

The client must be able to re-run the load without duplicating or corrupting data (R-05).
Invoice lines have no natural key in the source: the same invoice can contain the same
product more than once.

## Decision

Use natural primary keys for `customers`, `products` and `invoices`, and add `line_seq`
(the position of a line inside its invoice) to `invoice_lines` with
`UNIQUE (invoice_no, line_seq)`. Insert with `ON CONFLICT DO NOTHING`, except for
`products`, which uses `DO UPDATE` so a changed classification (`is_product`) is applied.
`schema.sql` uses `CREATE ... IF NOT EXISTS`.

## Alternatives considered

- **Truncate and reload.** Idempotent, but destroys data on a failed run and is not safe
  while someone is querying.
- **`COPY` into a staging table, then merge.** Faster, but more moving parts for a dataset
  of this size.
- **Surrogate key only.** Re-running would insert every line again.

## Consequences

- Running the load twice gives identical counts (customers 5,942, products 5,305, invoices
  53,623, invoice lines 1,033,031 in the first full run).
- `executemany` takes a few minutes for one million lines.
- `line_seq` depends on the order of the clean file, which is stable for the same input.
