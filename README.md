# Marlowe & Finch: Sales & Customer Analytics Toolkit

A small, reproducible analytics toolkit for Marlowe & Finch Giftware Ltd. It turns the raw
order export (the Online Retail II dataset) into a clean PostgreSQL database and answers the
management team's five business questions with versioned SQL.

Anyone should be able to rebuild everything from a fresh clone without asking the author.

## What it does

1. **Ingest** the raw Excel export and stage it as Parquet.
2. **Profile** the staged data and count its known quality problems.
3. **Clean** it with documented rules (remove, flag or keep) and before/after counts.
4. **Load** it into a normalized PostgreSQL schema. The load is idempotent: running it twice
   leaves the database unchanged.
5. **Analyse** it with SQL queries (CTEs and window functions) in `sql/`.

## Quick start (about 10 minutes)

### Prerequisites

- macOS or Linux (developed on macOS).
- PostgreSQL 14 or newer, running locally. `pg_isready` should print `accepting connections`.
  Docker also works:
  `docker run --name mf-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 5432:5432 -d postgres:16`
  (then create the database with `createdb -h localhost -U postgres marlowe_finch` and set
  `DATABASE_URL=postgresql://postgres@localhost:5432/marlowe_finch`).
- [uv](https://docs.astral.sh/uv/): `curl -LsSf https://astral.sh/uv/install.sh | sh`.
  uv installs Python 3.15 by itself.
- git.

### Setup

```bash
git clone https://github.com/Emiliano2122/marlowe-finch-analytics.git
cd marlowe-finch-analytics

# 1. Environment (creates .venv and installs the locked dependencies)
uv sync

# 2. Database
createdb marlowe_finch

# 3. Data: download the ZIP from
#    https://archive.ics.uci.edu/dataset/502/online+retail
#    unzip it and put online_retail_II.xlsx in data/raw/
mkdir -p data/raw
mv ~/Downloads/online_retail_II.xlsx data/raw/

# 4. Run the whole pipeline: ingest, clean and load (takes a few minutes)
uv run marlowe-finch run

# 5. Create the analytical views and run a query
psql marlowe_finch -f sql/00_views.sql
psql marlowe_finch -P pager=off -f sql/01_monthly_revenue.sql
```

The raw data is never committed (`data/` is in `.gitignore`). The pipeline looks for it at
`data/raw/online_retail_II.xlsx` and stops with a clear message if it is missing.

By default the loader connects to `postgresql://localhost:5432/marlowe_finch`. To use another
database, set `DATABASE_URL` before running the CLI, and use `psql "$DATABASE_URL" -f ...`
for the SQL files.

## Command-line tool

```bash
uv run marlowe-finch --help
```

| Command | What it does |
|---|---|
| `ingest` | Read the raw Excel export and stage it as Parquet |
| `profile` | Count data-quality issues in the staged data |
| `clean` | Apply the documented cleaning rules and print before/after counts |
| `load` | Load the clean data into PostgreSQL (idempotent) |
| `run` | Run `ingest`, `clean` and `load` in order |

Exit codes: `0` success, `1` missing input file or other runtime error, `2` usage error
(unknown command or option), `3` database error.

## Business questions and where they are answered

| Question | Queries |
|---|---|
| BQ-1 Revenue by month, country and product | `sql/01_monthly_revenue.sql`, `02_revenue_by_country.sql`, `03_top_products.sql` |
| BQ-2 Best customers | `sql/04_top_customers.sql` (net revenue), `05_rfm_segments.sql` |
| BQ-3 Repeat purchases | `sql/06_repeat_rate.sql`, `07_days_to_second_order.sql` |
| BQ-4 Cancellations and returns | `sql/08_cancellations_monthly.sql`, `09_cancellations_by_product.sql`, `10_cancellations_by_customer.sql` |
| BQ-5 Seasonality | `sql/11_seasonality_monthly.sql`, `12_orders_by_weekday.sql` |

Definitions (what counts as a sale or a return) live in `sql/00_views.sql`.
Query performance and the index decision are in `docs/performance.md`.

## Project structure

```
.
├── src/marlowe_finch/   ingest.py, profile.py, clean.py, load.py, cli.py
├── sql/                 schema.sql, 00_views.sql, 01-13 analytical queries
├── tests/               pytest tests for cleaning, loading and the CLI
├── docs/
│   ├── data_dictionary.md
│   ├── performance.md
│   ├── explain/         raw EXPLAIN (ANALYZE, BUFFERS) output
│   └── adr/             architecture decision records
├── ARCHITECTURE.md      approach, data flow, decisions, limitations
├── CHANGELOG.md
├── pyproject.toml       dependencies and tool settings
└── uv.lock              locked dependency versions
```

## Development

```bash
uv run pytest               # tests with coverage
uv run ruff check .         # lint
uv run ruff format .        # format
uv run pre-commit install   # run ruff and file checks on every commit
```

Work happens on feature branches. Every change goes through a pull request linked to an
issue, and commits follow [Conventional Commits](https://www.conventionalcommits.org/).

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): approach, data flow, key decisions and trade-offs.
- [docs/data_dictionary.md](docs/data_dictionary.md): every table and column, with source
  mapping and cleaning rules.
- [docs/performance.md](docs/performance.md): EXPLAIN analysis and index decision.
- [docs/adr/](docs/adr/): architecture decision records.
- [CHANGELOG.md](CHANGELOG.md): what changed in each version.

## Data attribution

This project uses the **Online Retail II** dataset.

> Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
> https://doi.org/10.24432/C5CG6D

Source: https://archive.ics.uci.edu/dataset/502/online+retail. The dataset is licensed under
[Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
Attribution is required wherever the data or results derived from it are published.

## License

The code in this repository is proposed under the **MIT License** (see `LICENSE`). It is
permissive and simple, and it does not conflict with the CC BY 4.0 terms of the dataset, which
apply to the data and to results derived from it. The client may choose a different license
at delivery.
