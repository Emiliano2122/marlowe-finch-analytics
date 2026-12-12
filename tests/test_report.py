"""Tests for the dashboard builder."""

from datetime import date

import pytest

from marlowe_finch.report import (
    build_dashboard,
    column_chart,
    hbar_chart,
    line_chart,
    money,
    nice_ceiling,
    report,
)


def sample_data() -> dict[str, list[dict]]:
    return {
        "monthly": [
            {"month": date(2011, 10, 1), "revenue": 1000.0},
            {"month": date(2011, 11, 1), "revenue": 1500.0},
            {"month": date(2011, 12, 1), "revenue": 400.0},
        ],
        "countries": [
            {"country": "United Kingdom", "revenue": 2500.0, "share_pct": 85.5}
        ],
        "products": [
            {"stock_code": "A1", "description": "HEART", "revenue": 900.0},
            {"stock_code": "B2", "description": None, "revenue": 500.0},
        ],
        "customers": [
            {"customer_id": 1, "country": "France", "net_revenue": 700.0},
        ],
        "segments": [
            {
                "segment": "Champions",
                "customers": 10,
                "revenue_share_pct": 68.1,
            }
        ],
        "repeat": [{"customers": 100, "repeat_rate_pct": 72.3}],
        "second_order": [
            {
                "median_days": 57.0,
                "p25_days": 21.0,
                "p75_days": 133.0,
                "within_30_days_pct": 31.4,
                "within_90_days_pct": 63.5,
            }
        ],
        "cancel_monthly": [
            {
                "month": date(2011, 11, 1),
                "returned_pct": 1.7,
                "overall_returned_pct": 3.7,
            },
            {
                "month": date(2011, 12, 1),
                "returned_pct": 28.3,
                "overall_returned_pct": 3.7,
            },
        ],
        "cancel_products": [
            {
                "stock_code": "A1",
                "description": "HEART",
                "returned_value": 90.0,
                "share_pct": 23.2,
            },
            {
                "stock_code": "B2",
                "description": "JAR",
                "returned_value": 70.0,
                "share_pct": 10.7,
            },
        ],
        "seasonality": [
            {"month_name": "Oct", "seasonal_index": 138},
            {"month_name": "Nov", "seasonal_index": 182},
        ],
        "weekday": [
            {"weekday": "Thu", "share_of_invoices_pct": 20.6},
            {"weekday": "Fri", "share_of_invoices_pct": 15.2},
        ],
    }


def test_money_formats_millions_thousands_and_units():
    assert money(1_450_000) == "£1.45M"
    assert money(580_987) == "£581k"
    assert money(950) == "£950"


def test_nice_ceiling_gives_round_axis_tops():
    assert nice_ceiling(1_453_265) == 2_000_000
    assert nice_ceiling(28.3) == 40
    assert nice_ceiling(0) == 1


def test_hbar_chart_escapes_labels_and_keeps_order():
    chart = hbar_chart("Top", "(£)", [("A & B", 10), ("C", 5)])
    assert "A &amp; B" in chart
    assert chart.index("A &amp; B") < chart.index(">C<")


def test_hbar_chart_without_items_is_still_valid_svg():
    assert "<svg" in hbar_chart("Top", "(£)", [])


def test_column_chart_draws_reference_line_and_marks_peaks():
    chart = column_chart("Index", "", [("Jan", 80), ("Feb", 120)], reference=100)
    assert 'class="ref"' in chart
    assert chart.count("#d9822b") == 1


def test_line_chart_has_one_dot_per_point_and_hollow_partial_month():
    chart = line_chart(
        "t", "u", [("Jan", 1), ("Feb", 2), ("Mar", 3)], partial_last=True
    )
    assert chart.count("<circle") == 3
    assert 'fill="#ffffff"' in chart


def test_build_dashboard_contains_every_business_question_and_attribution():
    page = build_dashboard(sample_data())
    for text in ["BQ-1", "BQ-2", "BQ-3", "BQ-4", "BQ-5", "Chen, D. (2012)"]:
        assert text in page


def test_build_dashboard_excludes_partial_month_from_peak():
    page = build_dashboard(sample_data())
    assert "Nov 2011" in page


def test_report_raises_when_sql_folder_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="repository root"):
        report(tmp_path / "missing", tmp_path / "out.html")
