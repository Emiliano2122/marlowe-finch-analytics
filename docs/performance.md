# Query performance and index decision

Evidence for requirement R-06. Raw `EXPLAIN (ANALYZE, BUFFERS)` output is stored in
[`docs/explain/`](explain/).

**Environment:** PostgreSQL 14.21 (Homebrew) on macOS, default configuration
(`work_mem` = 4 MB), about 1.03 million rows in `invoice_lines`.

**How to reproduce:**

```bash
(echo "EXPLAIN (ANALYZE, BUFFERS)"; cat sql/02_revenue_by_country.sql) | psql marlowe_finch
```

## 1. Two slow queries: `02` (revenue by country) and `12` (orders by weekday)

| | Query 02 | Query 12 |
|---|---|---|
| Main plan | Seq Scan on `invoice_lines`, two Hash Joins | Seq Scan on `invoice_lines`, two Hash Joins |
| Rows read from `invoice_lines` | about 1,027,000 (all of them) | about 1,027,000 (all of them) |
| Sort for `COUNT(DISTINCT ...)` | external merge, 46,456 kB on disk | external merge, 32,080 kB on disk |
| Execution time (EXPLAIN, first run) | 8,719 ms | 8,344 ms |
| Execution time (`\timing`, query log) | 3,914 ms | 3,768 ms |

The EXPLAIN figures come from a single first run with a cold cache, so they are
higher than the `\timing` figures taken while running all queries in sequence.

**What the plans show**

- Both queries aggregate the whole fact table, so reading every row is the correct
  plan. An index cannot reduce the work, and the planner does not use one.
- Most of the time goes to the hash joins over about one million rows and to the
  sorts required by `COUNT(DISTINCT invoice_no)` and `COUNT(DISTINCT customer_id)`.
- The sorts do not fit in the default `work_mem` (4 MB) and spill to disk.

**Decision:** no index for these queries. Raising `work_mem` would avoid the disk spill,
but a monthly analytical batch of a few seconds is acceptable, and changing server
settings is outside the scope of this repository.

## 2. Index decision: `idx_lines_stock_code` (query `13`)

Query `13` returns the monthly revenue of a single product (`stock_code = '85123A'`).
It touches about 5,600 of one million lines (roughly 0.5%), so the filter is selective.

| | Without index | With index |
|---|---|---|
| Scan on `invoice_lines` | Parallel Seq Scan (3 workers) | Bitmap Heap Scan via `idx_lines_stock_code` |
| Rows matched | about 5,640 | 5,645 |
| Execution time | **140.2 ms** | **43.4 ms** |

The index makes this query about **3.2 times faster**.

**Decision: keep the index.** Selective product drill-downs are a natural follow-up
to the top-products report (BQ-1), and the cost is small: the table is loaded in a
single batch, so the extra work on writes is paid once per load.

The index is defined in `sql/schema.sql` with `CREATE INDEX IF NOT EXISTS`.

## 3. Known limitations

- Each plan was measured once or twice on one machine; the figures show the order of
  magnitude, not a benchmark.
- `idx_invoices_customer` and `idx_invoices_date` were created up front but are not
  used by the current queries. They should be re-evaluated, and dropped if still unused,
  once the reports are final.
