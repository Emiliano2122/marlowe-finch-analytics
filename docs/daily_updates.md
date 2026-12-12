# Daily updates

Short written updates in the format yesterday / today / blockers (R-23).
There is no update for the weekend of 5 and 6 December.

## Tuesday 1 December
- **Yesterday:** Kickoff and planning. Project environment prepared (uv, ruff, pytest, pre-commit, repository).
- **Today:** Downloaded the dataset and ingested both sheets (1,067,371 rows) to Parquet. Profiled data quality: 243,007 rows without customer, 34,335 duplicates, 22,950 negative quantities. Merged PR #4.
- **Blockers:** None. Git push from the terminal needs a token, so I use GitHub Desktop for now.

## Wednesday 2 December
- **Yesterday:** Ingest and profiling merged (PR #4).
- **Today:** Implemented seven cleaning rules with before/after counts (1,067,371 to 1,033,031 rows) and 16 tests, 100% coverage on the cleaning code. Merged PR #6. Designed and created the PostgreSQL schema.
- **Blockers:** None.

## Thursday 3 December
- **Yesterday:** Cleaning rules merged; schema created.
- **Today:** Wrote the loader and ran it twice. Both runs give identical counts (customers 5,942, products 5,305, invoices 53,623, invoice lines 1,033,031), so the load is idempotent. Added loader tests.
- **Blockers:** None.

## Friday 4 December
- **Yesterday:** Idempotent loader working.
- **Today:** Merged PR #8 (schema and loader). Planned the command-line tool.
- **Blockers:** None.

## Monday 7 December
- **Yesterday:** Schema and loader merged.
- **Today:** Built the command-line tool (`ingest`, `profile`, `clean`, `load`, `run`) with `--help`, error messages and exit codes 0 to 3. 23 tests passing, 72% total coverage. Merged PR #10.
- **Blockers:** None.

## Tuesday 8 December
- **Yesterday:** Command-line tool merged.
- **Today:** Wrote the analytical views and 12 SQL queries for BQ-1 to BQ-5 and ran them on the full data. Found two orders (about 246k) that were sold and fully cancelled, and sample codes counted as products. Customers are now ranked by net revenue and sample, test and adjustment codes are non-products. Opened and merged the SQL pull request (PR #12).
- **Blockers:** None.

## Wednesday 9 December
- **Yesterday:** Queries and fixes merged.
- **Today:** EXPLAIN analysis of queries 02 and 12 (whole-table scans, no index helps) and an index experiment: 140 ms without the index, 43 ms with it (ADR-0001). Merged PR #13. Wrote the README, ARCHITECTURE, data dictionary, ADRs 0002 to 0005 and the changelog. Merged PR #15.
- **Blockers:** None.

## Thursday 10 December
- **Yesterday:** Performance analysis and documentation merged.
- **Today:** Preliminary review. Release v0.1.0, client added as collaborator, project board with estimates.
- **Blockers:** None. Time is tight for the final review: the `report` command, dashboard, insights report and the lazy imports experiment are still open.
