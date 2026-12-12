# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2026-12-11

Final delivery: every business question is answered from the database, the results
are available as a dashboard and a two-page report, and the tool is documented.

### Added
- `report` command and HTML dashboard (`reports/dashboard.html`) with a PDF export.
- Two-page insights report with five recommendations (`reports/insights_report.pdf`).
- Start-up time experiment with eager and lazy imports (`experiments/`) and ADR-0006.
- Daily updates (`docs/daily_updates.md`).

### Changed
- The command-line tool uses lazy imports (PEP 810): `--help` starts about 12 times
  faster (973 ms to 80 ms at the median).

## [0.1.0] - 2026-12-09

First tagged version: the pipeline works end to end and the business questions can be
answered from SQL.

### Added
- Project tooling: uv, ruff, pytest with coverage, pre-commit (#2).
- `ingest`: reads both sheets of the raw export and stages them as Parquet.
- `profile`: counts duplicates, missing values, negative quantities, zero prices,
  cancellations and non-product codes (#4).
- `clean`: seven documented rules with before/after counts, and tests (#6).
- PostgreSQL schema and idempotent `load` (#8).
- Command-line interface with `ingest`, `profile`, `clean`, `load` and `run` (#10).
- Analytical views and 13 SQL queries answering BQ-1 to BQ-5 (#12).
- EXPLAIN analysis, index decision and `docs/performance.md`.
- README, ARCHITECTURE, data dictionary and ADRs (#15).

### Fixed
- Sample, test and adjustment stock codes are treated as non-products.
- Best customers are ranked by net revenue.
