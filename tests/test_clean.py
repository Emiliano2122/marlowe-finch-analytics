"""Tests for the cleaning rules."""

from pathlib import Path

import pandas as pd
import pytest

from marlowe_finch.clean import (
    clean,
    clean_frame,
    drop_exact_duplicates,
    drop_negative_prices,
    flag_adjustments,
    flag_cancellations,
    flag_free_items,
    flag_non_products,
    normalize_customer_id,
)


def make_frame(**overrides) -> pd.DataFrame:
    base = {
        "invoice": ["500001"],
        "stock_code": ["85123A"],
        "description": ["WHITE HANGING HEART"],
        "quantity": [6],
        "invoice_date": [pd.Timestamp("2010-12-01 08:26:00")],
        "price": [2.55],
        "customer_id": [17850.0],
        "country": ["United Kingdom"],
    }
    base.update(overrides)
    return pd.DataFrame(base)


def test_drop_exact_duplicates_keeps_one_copy():
    df = pd.concat([make_frame(), make_frame()], ignore_index=True)
    assert len(drop_exact_duplicates(df)) == 1


def test_drop_exact_duplicates_keeps_different_rows():
    df = pd.concat([make_frame(), make_frame(quantity=[7])], ignore_index=True)
    assert len(drop_exact_duplicates(df)) == 2


def test_drop_negative_prices_removes_only_negative():
    df = pd.concat(
        [make_frame(price=[-5.0]), make_frame(price=[0.0]), make_frame()],
        ignore_index=True,
    )
    result = drop_negative_prices(df)
    assert len(result) == 2
    assert (result["price"] >= 0).all()


def test_flag_cancellations():
    df = pd.concat([make_frame(invoice=["C500002"]), make_frame()], ignore_index=True)
    assert flag_cancellations(df)["is_cancellation"].tolist() == [True, False]


def test_flag_adjustments_excludes_cancellations():
    df = pd.concat(
        [
            make_frame(invoice=["C500002"], quantity=[-1]),
            make_frame(quantity=[-3]),
            make_frame(),
        ],
        ignore_index=True,
    )
    result = flag_adjustments(flag_cancellations(df))
    assert result["is_adjustment"].tolist() == [False, True, False]


def test_flag_free_items_needs_positive_quantity():
    df = pd.concat(
        [
            make_frame(price=[0.0]),
            make_frame(price=[0.0], quantity=[-1]),
            make_frame(),
        ],
        ignore_index=True,
    )
    assert flag_free_items(df)["is_free_item"].tolist() == [True, False, False]


@pytest.mark.parametrize(
    "code", ["POST", "post", "BANK CHARGES", "M", "DOT", "S", "ADJUST"]
)
def test_flag_non_products_detects_known_codes(code):
    result = flag_non_products(make_frame(stock_code=[code]))
    assert not result["is_product"].iloc[0]


def test_flag_non_products_keeps_real_products():
    assert flag_non_products(make_frame())["is_product"].iloc[0]


def test_normalize_customer_id_keeps_missing_as_null():
    df = pd.concat([make_frame(), make_frame(customer_id=[None])], ignore_index=True)
    result = normalize_customer_id(df)
    assert result["customer_id"].iloc[0] == 17850
    assert pd.isna(result["customer_id"].iloc[1])


def test_clean_frame_report_has_one_entry_per_rule():
    df = pd.concat([make_frame(), make_frame()], ignore_index=True)
    result, report = clean_frame(df)
    assert len(report) == 7
    assert report[0] == {"rule": "exact duplicates removed", "before": 2, "after": 1}
    assert len(result) == 1


def test_clean_raises_when_staged_file_is_missing(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="Run the ingest step first"):
        clean(tmp_path / "missing.parquet", tmp_path / "out.parquet")


def test_clean_writes_output_file(tmp_path: Path):
    staged = tmp_path / "raw.parquet"
    out = tmp_path / "clean.parquet"
    make_frame().to_parquet(staged, index=False)
    report = clean(staged, out)
    assert out.exists()
    assert report[-1]["after"] == 1
