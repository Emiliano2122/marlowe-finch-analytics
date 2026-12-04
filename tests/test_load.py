"""Tests for the loader's table-building logic."""

import pandas as pd

from marlowe_finch.clean import clean_frame
from marlowe_finch.load import build_tables


def sample() -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "invoice": ["500001", "500001", "C500002"],
            "stock_code": ["85123A", "POST", "85123A"],
            "description": ["HEART", "POSTAGE", "HEART"],
            "quantity": [6, 1, -1],
            "invoice_date": pd.to_datetime(["2010-12-01 08:26:00"] * 3),
            "price": [2.55, 18.0, 2.55],
            "customer_id": [17850.0, 17850.0, None],
            "country": ["United Kingdom"] * 3,
        }
    )
    return clean_frame(df)[0]


def test_build_tables_splits_into_four_tables():
    tables = build_tables(sample())
    assert set(tables) == {"customers", "products", "invoices", "invoice_lines"}


def test_one_row_per_invoice_and_customer():
    tables = build_tables(sample())
    assert len(tables["invoices"]) == 2
    assert len(tables["customers"]) == 1


def test_line_sequence_restarts_per_invoice():
    lines = build_tables(sample())["invoice_lines"]
    first = lines[lines["invoice_no"] == "500001"]["line_seq"].tolist()
    assert first == [1, 2]


def test_non_product_code_is_flagged_in_products():
    products = build_tables(sample())["products"].set_index("stock_code")
    assert not products.loc["POST", "is_product"]
    assert products.loc["85123A", "is_product"]
