"""Ingest step: read the raw Excel export and stage it as Parquet."""

from pathlib import Path

import pandas as pd

RAW_FILE = Path("data/raw/online_retail_II.xlsx")
STAGED_FILE = Path("data/staged/online_retail_raw.parquet")

COLUMNS = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}


def ingest(raw_file: Path = RAW_FILE, staged_file: Path = STAGED_FILE) -> int:
    """Read every sheet of the raw file, stack them and write Parquet.

    Returns the number of rows staged.
    """
    if not raw_file.exists():
        raise FileNotFoundError(
            f"Raw file not found: {raw_file}. See README for download instructions."
        )

    sheets = pd.read_excel(
        raw_file,
        sheet_name=None,
        dtype={
            "Invoice": str,
            "StockCode": str,
            "Description": str,
            "Country": str,
        },
    )
    df = pd.concat(sheets.values(), ignore_index=True)
    df = df.rename(columns=COLUMNS)

    staged_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(staged_file, index=False)
    return len(df)
