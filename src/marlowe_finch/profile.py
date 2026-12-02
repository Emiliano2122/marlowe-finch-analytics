"""Profile the staged data: count the known quality problems."""

from pathlib import Path

import pandas as pd

STAGED_FILE = Path("data/staged/online_retail_raw.parquet")

# Stock codes that are not products (fees, postage, manual adjustments...)
NON_PRODUCT_CODES = {"POST", "D", "DOT", "M", "BANK CHARGES", "CRUK", "AMAZONFEE"}


def profile(staged_file: Path = STAGED_FILE) -> dict[str, int]:
    """Return counts for each known data-quality issue."""
    df = pd.read_parquet(staged_file)
    invoice = df["invoice"].astype(str)
    code = df["stock_code"].astype(str).str.upper()

    return {
        "rows": len(df),
        "missing_customer_id": int(df["customer_id"].isna().sum()),
        "missing_description": int(df["description"].isna().sum()),
        "exact_duplicates": int(df.duplicated().sum()),
        "negative_quantity": int((df["quantity"] < 0).sum()),
        "zero_price": int((df["price"] == 0).sum()),
        "negative_price": int((df["price"] < 0).sum()),
        "cancelled_invoices_c": int(invoice.str.startswith("C").sum()),
        "non_product_codes": int(code.isin(NON_PRODUCT_CODES).sum()),
        "date_min": str(df["invoice_date"].min()),
        "date_max": str(df["invoice_date"].max()),
    }
