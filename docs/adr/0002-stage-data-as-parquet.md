# ADR-0002: Stage data as Parquet between pipeline steps

- **Date:** 2026-12-01 (recorded 2026-12-09)
- **Status:** Accepted

## Context

The raw export is an Excel file with about one million rows in two sheets. Reading it takes
one to two minutes, and pandas cannot write a column that mixes numbers and text to
columnar formats.

## Decision

`ingest` reads the Excel file once, fixes the column types (text columns read as text) and
writes `data/staged/online_retail_raw.parquet`. `clean` and `profile` read that file.

## Alternatives considered

- **CSV.** Human readable, but loses column types and is slower to read.
- **Re-read the Excel in every step.** Simple, but each run costs a minute or two.
- **Load the raw data straight into PostgreSQL.** Moves cleaning into SQL and makes it
  harder to unit-test.

## Consequences

- Later steps start in seconds and keep their column types.
- The staged files are derived data and are not committed (`data/` is ignored).
- The `pyarrow` dependency is required.
