"""Load step: write the clean Parquet into PostgreSQL, idempotently (R-05)."""

import os
from pathlib import Path

import pandas as pd
import psycopg

CLEAN_FILE = Path("data/staged/online_retail_clean.parquet")
SCHEMA_FILE = Path("sql/schema.sql")
DEFAULT_URL = "postgresql://localhost:5432/marlowe_finch"


def database_url() -> str:
    """Connection string from DATABASE_URL, with a local default."""
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


def build_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split the clean frame into the four normalized tables."""
    df = df.sort_values(["invoice_date", "invoice"], kind="stable").copy()

    customers = (
        df.dropna(subset=["customer_id"])
        .drop_duplicates("customer_id", keep="last")[["customer_id", "country"]]
        .astype({"customer_id": "int64"})
    )

    descriptions = df.dropna(subset=["description"])
    top_description = (
        descriptions.groupby("stock_code")["description"]
        .agg(lambda s: s.value_counts().index[0])
        .rename("description")
    )
    products = (
        df.groupby("stock_code")["is_product"]
        .all()
        .rename("is_product")
        .to_frame()
        .join(top_description)
        .reset_index()[["stock_code", "description", "is_product"]]
    )

    invoices = df.drop_duplicates("invoice", keep="first")[
        ["invoice", "customer_id", "invoice_date", "country", "is_cancellation"]
    ].rename(columns={"invoice": "invoice_no"})

    lines = df.copy()
    lines["line_seq"] = lines.groupby("invoice").cumcount() + 1
    lines = lines.rename(columns={"invoice": "invoice_no", "price": "unit_price"})[
        [
            "invoice_no",
            "line_seq",
            "stock_code",
            "quantity",
            "unit_price",
            "is_adjustment",
            "is_free_item",
        ]
    ]
    return {
        "customers": customers,
        "products": products,
        "invoices": invoices,
        "invoice_lines": lines,
    }


def _rows(frame: pd.DataFrame):
    """Yield plain Python tuples, turning pandas NA values into None."""
    clean = frame.astype(object).where(frame.notna(), None)
    return clean.itertuples(index=False, name=None)


INSERTS = {
    "customers": (
        "INSERT INTO customers (customer_id, country) VALUES (%s, %s) "
        "ON CONFLICT (customer_id) DO NOTHING"
    ),
    "products": (
        "INSERT INTO products (stock_code, description, is_product) "
        "VALUES (%s, %s, %s) ON CONFLICT (stock_code) DO UPDATE "
        "SET description = EXCLUDED.description, is_product = EXCLUDED.is_product"
    ),
    "invoices": (
        "INSERT INTO invoices "
        "(invoice_no, customer_id, invoice_date, country, is_cancellation) "
        "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (invoice_no) DO NOTHING"
    ),
    "invoice_lines": (
        "INSERT INTO invoice_lines (invoice_no, line_seq, stock_code, quantity, "
        "unit_price, is_adjustment, is_free_item) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (invoice_no, line_seq) DO NOTHING"
    ),
}
LOAD_ORDER = ["customers", "products", "invoices", "invoice_lines"]


def load(
    clean_file: Path = CLEAN_FILE,
    schema_file: Path = SCHEMA_FILE,
    url: str | None = None,
) -> dict[str, int]:
    """Create the schema if needed and load every table.

    Returns the number of rows in each table after loading. Running it twice
    leaves the database unchanged.
    """
    if not clean_file.exists():
        raise FileNotFoundError(
            f"Clean file not found: {clean_file}. Run the clean step first."
        )
    tables = build_tables(pd.read_parquet(clean_file))

    with psycopg.connect(url or database_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(schema_file.read_text())
            for name in LOAD_ORDER:
                cur.executemany(INSERTS[name], _rows(tables[name]))
        counts = {}
        for name in LOAD_ORDER:
            counts[name] = conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
    return counts
