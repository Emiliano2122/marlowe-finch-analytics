# Architecture

## Approach

The toolkit is a small batch pipeline that ends in a PostgreSQL database. Each stage reads
the output of the previous one and can be run on its own, so a problem can be found and fixed
at the stage where it happens. All analysis is done in SQL against the database, which
makes every number reproducible and checkable by anyone with a SQL client.

The main design goal is that the next person can understand and re-run the project without
calling the author. Because of that, the code is split into short modules (one per stage),
cleaning is written as one small function per rule, and the definitions used in the analysis
live in a single place (`sql/00_views.sql`).

## Data flow

```
online_retail_II.xlsx           data/raw/                  (never committed)
        |  marlowe-finch ingest
        v
online_retail_raw.parquet       data/staged/               (never committed)
        |  marlowe-finch profile   (counts problems, writes nothing)
        |  marlowe-finch clean
        v
online_retail_clean.parquet     data/staged/
        |  marlowe-finch load      (schema + idempotent upserts)
        v
PostgreSQL: customers, products, invoices, invoice_lines
        |  sql/00_views.sql
        v
views: sales_lines, return_lines
        |  sql/01-13 queries
        v
answers to BQ-1 to BQ-5
```

## Cleaning rules

The raw file has 1,067,371 rows (two sheets, 1 Dec 2009 to 9 Dec 2011). Rules are applied in
this order and the CLI prints the before/after count of each one.

| # | Problem found by `profile` | Rows | Treatment | Rows after |
|---|---|---|---|---|
| 1 | Exact duplicate rows | 34,335 | Remove | 1,033,036 |
| 2 | Negative price (bad-debt adjustments) | 5 | Remove | 1,033,031 |
| 3 | Invoice number starting with "C" (cancellations) | 19,494 | Keep, flag `is_cancellation` | unchanged |
| 4 | Negative quantity without "C" (stock adjustments) | about 3,500 | Keep, flag `is_adjustment` | unchanged |
| 5 | Zero price with positive quantity (free items) | 6,202 | Keep, flag `is_free_item` | unchanged |
| 6 | Non-product codes (postage, fees, samples, tests) | 5,332 or more | Keep, flag `is_product = false` | unchanged |
| 7 | Missing customer id | 243,007 | Keep with NULL customer | unchanged |

Missing descriptions (4,382 rows) are kept as NULL. The `Description` column also contains
numbers mixed with text, so it is read as text at ingestion.

## Key decisions

Short records of each decision are in [docs/adr/](docs/adr/).

| Decision | Alternatives considered | Why this one |
|---|---|---|
| Stage data as Parquet between steps | CSV; re-read the Excel every time; load straight into PostgreSQL | Fast to read, keeps column types, and the slow Excel read happens once |
| Flag rows instead of deleting them | Delete problem rows; move them to separate tables | Nothing is lost, every treatment is auditable, and the analysis decides what to include |
| Natural keys plus `line_seq` for invoice lines | Surrogate key only | A unique key on `(invoice_no, line_seq)` makes reloading safe |
| Idempotent load with `INSERT ... ON CONFLICT` | Truncate and reload; `COPY` into a staging table and merge | Simple and safe to re-run; slower than `COPY` but fine at this size |
| One definition of "sale" and "return" in views | Repeat the filters in every query | The same numbers everywhere, which was the client's main complaint |
| `argparse` CLI with plain functions | Click or Typer | No extra dependency and enough for five subcommands |
| Analysis in SQL, not pandas | Notebooks | Reproducible from the database and reviewable as plain files |

## Trade-offs

- **Gross vs net revenue.** `sales_lines` excludes cancellation invoices but does not subtract
  them. Rankings of customers use net revenue (sales minus returns), because two very large
  orders were sold and then fully cancelled and would otherwise distort them.
- **Speed vs simplicity of loading.** `executemany` takes a few minutes for one million rows.
  `COPY` would be faster but needs a staging table and a merge step.
- **Indexes.** Only selective lookups benefit from an index; the whole-table aggregations do
  not. See `docs/performance.md`.

## Known limitations

- The CLI has no `report` command yet. The SQL files are run with `psql`.
- There is no dashboard or insights report in the repository yet.
- Tests cover cleaning, table building and the CLI. `ingest` and `profile` have minimal
  tests, and the database load is not tested against a real PostgreSQL.
- Each customer gets the country of their most recent invoice. A customer who ordered from
  several countries is stored once.
- A product gets its most frequent description. The same stock code appears with several
  descriptions in the raw data.
- `line_seq` is derived from the sort order of the clean file. It is stable for the same input
  file but could shift if the raw export is re-generated in a different order.
- December 2011 is incomplete (the data ends on 9 December), so seasonality queries exclude it.
- `idx_invoices_customer` and `idx_invoices_date` are not used by the current queries and
  should be reviewed.
- The startup-time experiment with lazy imports (PEP 810) is not done yet.

## What I would do next

1. Add a `report` command that runs the queries and exports the results.
2. Build the dashboard and the two-page insights report from those results.
3. Measure lazy imports against eager imports in the CLI and record the decision in an ADR.
4. Load with `COPY` and test the loader against a temporary PostgreSQL database.
5. Add a CI job that runs ruff and pytest on every pull request.
