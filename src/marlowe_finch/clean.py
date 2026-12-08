"""Clean step: apply documented treatment rules to the staged data."""

from pathlib import Path

import pandas as pd

STAGED_FILE = Path("data/staged/online_retail_raw.parquet")
CLEAN_FILE = Path("data/staged/online_retail_clean.parquet")

# Stock codes that are not products (fees, postage, manual adjustments...)
NON_PRODUCT_CODES = {
    "POST",
    "D",
    "DOT",
    "M",
    "BANK CHARGES",
    "CRUK",
    "AMAZONFEE",
    "S",
    "B",
    "ADJUST",
    "ADJUST2",
    "TEST001",
    "TEST002",
    "PADS",
}


def drop_exact_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 1: remove rows that are exact copies of another row."""
    return df.drop_duplicates().reset_index(drop=True)


def drop_negative_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 2: remove negative prices (bad-debt adjustments, not sales)."""
    return df[df["price"] >= 0].reset_index(drop=True)


def flag_cancellations(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 3: invoices starting with 'C' are cancellations/returns."""
    df = df.copy()
    df["is_cancellation"] = df["invoice"].astype(str).str.startswith("C")
    return df


def flag_adjustments(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 4: negative quantity without 'C' is a stock adjustment."""
    df = df.copy()
    df["is_adjustment"] = (df["quantity"] < 0) & ~df["is_cancellation"]
    return df


def flag_free_items(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 5: zero price with positive quantity is a free item."""
    df = df.copy()
    df["is_free_item"] = (df["price"] == 0) & (df["quantity"] > 0)
    return df


def flag_non_products(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 6: fees, postage and manual lines are not products."""
    df = df.copy()
    code = df["stock_code"].astype(str).str.upper()
    df["is_product"] = ~code.isin(NON_PRODUCT_CODES)
    return df


def normalize_customer_id(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 7: keep rows without customer; store ids as nullable integers."""
    df = df.copy()
    df["customer_id"] = df["customer_id"].astype("Int64")
    return df


def clean_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Apply every rule in order and return the data plus a before/after report."""
    steps = [
        ("exact duplicates removed", drop_exact_duplicates),
        ("negative prices removed", drop_negative_prices),
        ("cancellations flagged", flag_cancellations),
        ("adjustments flagged", flag_adjustments),
        ("free items flagged", flag_free_items),
        ("non-product lines flagged", flag_non_products),
        ("customer id normalized", normalize_customer_id),
    ]
    report = []
    for name, rule in steps:
        before = len(df)
        df = rule(df)
        report.append({"rule": name, "before": before, "after": len(df)})
    return df, report


def clean(staged_file: Path = STAGED_FILE, clean_file: Path = CLEAN_FILE) -> list[dict]:
    """Read the staged file, clean it, write the result and return the report."""
    if not staged_file.exists():
        raise FileNotFoundError(
            f"Staged file not found: {staged_file}. Run the ingest step first."
        )
    df, report = clean_frame(pd.read_parquet(staged_file))
    clean_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(clean_file, index=False)
    return report
