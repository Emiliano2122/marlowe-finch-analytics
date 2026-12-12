# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planned
- Lazy imports experiment (PEP 810) and its ADR.

## [0.1.0] - 2026-12-09

First tagged version: the pipeline works end to end and the business questions can be
answered from SQL.

### Added
- report command and HTML dashboard (reports/dashboard.html).
- Project tooling: uv, ruff, pytest with coverage, pre-commit (#2).
- `ingest`: reads both sheets of the raw export and stages them as Parquet.
- `profile`: counts duplicates, missing values, negative quantities, zero prices,
  cancellations and non-product codes (#4).
- `clean`: seven documented rules with before/after counts, and tests (#6).
- PostgreSQL schema and idempotent `load` (#8).
- Command-line interface with `ingest`, `profile`, `clean`, `load` and `run` (#10).
- Analytical views and 13 SQL queries answering BQ-1 to BQ-5.
- EXPLAIN analysis, index decision and `docs/performance.md`.
- README, ARCHITECTURE, data dictionary and ADRs.

### Fixed
- Sample, test and adjustment stock codes are treated as non-products.
- Best customers are ranked by net revenue.
