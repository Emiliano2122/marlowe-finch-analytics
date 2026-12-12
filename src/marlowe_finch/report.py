"""Report step: run the analytical queries and build an HTML dashboard.

The dashboard is one self-contained HTML file (no JavaScript, no external
libraries). Charts are drawn as inline SVG, so the file opens in any browser
and can be printed to PDF (R-07, R-09).
"""

import math
from datetime import date
from html import escape
from pathlib import Path

import psycopg

from marlowe_finch.load import database_url

SQL_DIR = Path("sql")
OUTPUT_FILE = Path("reports/dashboard.html")
PARTIAL_MONTH = date(2011, 12, 1)  # the data ends on 9 December 2011

QUERIES = {
    "monthly": "01_monthly_revenue.sql",
    "countries": "02_revenue_by_country.sql",
    "products": "03_top_products.sql",
    "customers": "04_top_customers.sql",
    "segments": "05_rfm_segments.sql",
    "repeat": "06_repeat_rate.sql",
    "second_order": "07_days_to_second_order.sql",
    "cancel_monthly": "08_cancellations_monthly.sql",
    "cancel_products": "09_cancellations_by_product.sql",
    "seasonality": "11_seasonality_monthly.sql",
    "weekday": "12_orders_by_weekday.sql",
}

BLUE = "#1f4e79"
ORANGE = "#d9822b"


# ---------------------------------------------------------------- formatting


def number(value: float) -> str:
    return f"{value:,.0f}"


def percent(value: float) -> str:
    return f"{value:.1f}%"


def money(value: float) -> str:
    if value >= 1_000_000:
        return f"£{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"£{value / 1_000:,.0f}k"
    return f"£{value:,.0f}"


def shorten(label: str, limit: int = 32) -> str:
    return label if len(label) <= limit else label[: limit - 1] + "…"


def to_float(value) -> float:
    return float(value) if value is not None else 0.0


# -------------------------------------------------------------------- charts


def figure(title: str, unit: str, svg: str, wide: bool = False) -> str:
    css = "chart wide" if wide else "chart"
    return (
        f'<figure class="{css}"><figcaption>{escape(title)} '
        f"<span>{escape(unit)}</span></figcaption>{svg}</figure>"
    )


def hbar_chart(title, unit, items, fmt=number, color=BLUE) -> str:
    """Horizontal bars in the given order (largest first)."""
    width, label_w, value_w, row_h = 560, 250, 70, 26
    bar_max = width - label_w - value_w
    top = max((value for _, value in items), default=0) or 1
    rows = []
    for i, (label, value) in enumerate(items):
        y = i * row_h
        w = max(value, 0) / top * bar_max
        rows.append(
            f'<text x="{label_w - 8}" y="{y + 17}" text-anchor="end" '
            f'class="lbl">{escape(shorten(label))}</text>'
            f'<rect x="{label_w}" y="{y + 4}" width="{w:.1f}" '
            f'height="{row_h - 8}" fill="{color}" rx="2"/>'
            f'<text x="{label_w + w + 6:.1f}" y="{y + 17}" '
            f'class="val">{escape(fmt(value))}</text>'
        )
    height = max(len(items), 1) * row_h
    svg = (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title)}">{"".join(rows)}</svg>'
    )
    return figure(title, unit, svg)


def column_chart(
    title, unit, items, fmt=number, reference=None, reference_label=""
) -> str:
    """Vertical columns in the given order. Above-reference columns are orange."""
    width, height, bottom, head = 560, 215, 28, 22
    plot_h = height - bottom - head
    values = [value for _, value in items]
    top = max(values + ([reference] if reference else [])) or 1
    slot = width / max(len(items), 1)
    bar_w = slot * 0.62
    parts = []
    for i, (label, value) in enumerate(items):
        h = max(value, 0) / top * plot_h
        x = i * slot + (slot - bar_w) / 2
        y = height - bottom - h
        color = ORANGE if reference is not None and value > reference else BLUE
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" '
            f'height="{h:.1f}" fill="{color}" rx="2"/>'
            f'<text x="{x + bar_w / 2:.1f}" y="{y - 5:.1f}" '
            f'text-anchor="middle" class="val">{escape(fmt(value))}</text>'
            f'<text x="{x + bar_w / 2:.1f}" y="{height - 10}" '
            f'text-anchor="middle" class="lbl">{escape(label)}</text>'
        )
    if reference is not None:
        ry = height - bottom - reference / top * plot_h
        parts.append(
            f'<line x1="0" x2="{width}" y1="{ry:.1f}" y2="{ry:.1f}" class="ref"/>'
            f'<text x="{width}" y="{ry - 4:.1f}" text-anchor="end" '
            f'class="lbl">{escape(reference_label)}</text>'
        )
    svg = (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title)}">{"".join(parts)}</svg>'
    )
    return figure(title, unit, svg)


def nice_ceiling(value: float) -> float:
    """Smallest 'round' top (4 equal steps of 1, 2, 2.5 or 5 x 10^k) above value."""
    if value <= 0:
        return 1.0
    raw_step = value / 4
    magnitude = 10 ** math.floor(math.log10(raw_step))
    for factor in (1, 2, 2.5, 5, 10):
        if raw_step <= factor * magnitude:
            return factor * magnitude * 4
    return 10 * magnitude * 4


def line_chart(title, unit, points, fmt=money, partial_last=False, wide=True) -> str:
    """Line over time. The last point is hollow when it is a partial period."""
    width, height = (1120, 215) if wide else (560, 250)
    step_x = 3 if wide else 4
    left, right, head, bottom = 64, 40, 14, 34
    plot_w, plot_h = width - left - right, height - head - bottom
    top = nice_ceiling(max((value for _, value in points), default=0))
    count = len(points)

    def x_at(i: int) -> float:
        return left + (plot_w * i / (count - 1) if count > 1 else plot_w / 2)

    def y_at(value: float) -> float:
        return head + plot_h - value / top * plot_h

    parts = []
    for step in range(5):
        tick = top * step / 4
        y = y_at(tick)
        parts.append(
            f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" '
            f'class="grid"/>'
            f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" '
            f'class="lbl">{escape(fmt(tick))}</text>'
        )
    path = " ".join(f"{x_at(i):.1f},{y_at(v):.1f}" for i, (_, v) in enumerate(points))
    parts.append(
        f'<polyline points="{path}" fill="none" stroke="{BLUE}" stroke-width="2.5"/>'
    )
    for i, (label, value) in enumerate(points):
        partial = partial_last and i == count - 1
        fill = "#ffffff" if partial else BLUE
        parts.append(
            f'<circle cx="{x_at(i):.1f}" cy="{y_at(value):.1f}" r="4" '
            f'fill="{fill}" stroke="{BLUE}" stroke-width="2"/>'
        )
        if i % step_x == 0:
            parts.append(
                f'<text x="{x_at(i):.1f}" y="{height - 12}" text-anchor="middle" '
                f'class="lbl">{escape(label)}</text>'
            )
    svg = (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title)}">{"".join(parts)}</svg>'
    )
    return figure(title, unit, svg, wide=wide)


# ------------------------------------------------------------------ database


def run_query(conn, sql_file: Path) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(sql_file.read_text())
        names = [column.name for column in cur.description]
        return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]


def collect(conn, sql_dir: Path = SQL_DIR) -> dict[str, list[dict]]:
    """Create the views, then run every query used by the dashboard."""
    with conn.cursor() as cur:
        cur.execute((sql_dir / "00_views.sql").read_text())
    return {key: run_query(conn, sql_dir / name) for key, name in QUERIES.items()}


# ----------------------------------------------------------------- dashboard

STYLE = """
@page { size: A4 landscape; margin: 8mm; }
* { box-sizing: border-box; }
figure { margin: 0; }
body { margin: 0 auto; max-width: 1180px; padding: 20px; color: #1b1f24;
  font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; }
h1 { margin: 0 0 4px; font-size: 26px; }
.sub { margin: 0 0 14px; color: #555; font-size: 13px; }
h2 { margin: 22px 0 4px; font-size: 18px; color: #1f4e79;
  border-bottom: 2px solid #1f4e79; padding-bottom: 3px; }
.take { margin: 6px 0 10px; font-size: 14px; }
.kpi { display: inline-block; vertical-align: top; width: 19%; margin: 0 0.5% 8px;
  border: 1px solid #d0d5dc; border-radius: 6px; padding: 8px 12px;
  background: #f6f8fa; }
.kpi b { display: block; font-size: 22px; color: #1f4e79; }
.kpi span { font-size: 12px; color: #555; }
.row { display: table; width: 100%; table-layout: fixed; break-inside: avoid; }
.row .chart { display: table-cell; width: 50%; vertical-align: top;
  padding: 0 16px 10px 0; }
.row .chart + .chart { padding: 0 0 10px 16px; }
.chart.wide { display: block; width: 100%; padding: 0 0 10px; break-inside: avoid; }
figcaption { font-size: 14px; font-weight: 600; margin-bottom: 4px; }
figcaption span { font-weight: 400; color: #555; font-size: 12px; }
svg { width: 100%; height: auto; display: block; }
.lbl { font: 12px Arial, sans-serif; fill: #333; }
.val { font: 600 12px Arial, sans-serif; fill: #111; }
.grid { stroke: #e1e4e8; stroke-width: 1; }
.ref { stroke: #555; stroke-width: 1; stroke-dasharray: 4 3; }
.note { font-size: 12px; color: #555; margin: 6px 0; }
footer { margin-top: 10px; font-size: 11px; color: #555;
  border-top: 1px solid #d0d5dc; padding-top: 8px; }
.pagebreak { break-before: page; }
@media print { body { padding: 0; max-width: none; } }
"""


def kpi(value: str, label: str) -> str:
    return f'<div class="kpi"><b>{escape(value)}</b><span>{escape(label)}</span></div>'


def rows_of_charts(charts: list[str]) -> str:
    """Wide charts take a full row; the others are placed two per row."""
    html_parts, pending = [], []

    def flush() -> None:
        if pending:
            html_parts.append(f'<div class="row">{"".join(pending)}</div>')
            pending.clear()

    for chart in charts:
        if 'class="chart wide"' in chart:
            flush()
            html_parts.append(chart)
        else:
            pending.append(chart)
            if len(pending) == 2:
                flush()
    flush()
    return "".join(html_parts)


def section(title: str, takeaway: str, charts: list[str], css: str = "") -> str:
    return (
        f'<section class="{css}"><h2>{escape(title)}</h2>'
        f'<p class="take">{escape(takeaway)}</p>{rows_of_charts(charts)}</section>'
    )


def build_dashboard(data: dict[str, list[dict]]) -> str:
    """Turn the query results into one HTML page."""
    monthly = data["monthly"]
    repeat = data["repeat"][0]
    second = data["second_order"][0]
    cancel = data["cancel_monthly"]

    month_points = [
        (m["month"].strftime("%b %Y"), to_float(m["revenue"])) for m in monthly
    ]
    complete = [
        (m["month"].strftime("%b %Y"), to_float(m["revenue"]))
        for m in monthly
        if m["month"] != PARTIAL_MONTH
    ]
    peak_label, peak_value = max(complete, key=lambda p: p[1])
    total = sum(value for _, value in month_points)
    overall_returned = to_float(cancel[0]["overall_returned_pct"]) if cancel else 0.0
    repeat_rate = to_float(repeat["repeat_rate_pct"])
    median_days = to_float(second["median_days"])

    kpis = "".join(
        [
            kpi(money(total), "Revenue, Dec 2009 to 9 Dec 2011"),
            kpi(number(to_float(repeat["customers"])), "Customers with an id"),
            kpi(percent(repeat_rate), "Customers who buy again"),
            kpi(f"{median_days:.0f} days", "Median time to second order"),
            kpi(percent(overall_returned), "Returns as share of sales"),
        ]
    )

    top_country = data["countries"][0]
    bq1 = section(
        "BQ-1 Revenue: months, countries and products",
        f"{top_country['country']} brings {percent(to_float(top_country['share_pct']))}"
        f" of revenue. The strongest complete month is {peak_label}"
        f" ({money(peak_value)}).",
        [
            line_chart(
                "Revenue per month",
                "(£; the hollow last point is a partial month)",
                month_points,
                partial_last=month_points[-1][0] == PARTIAL_MONTH.strftime("%b %Y"),
            ),
            hbar_chart(
                "Top 8 countries by revenue",
                "(£)",
                [(r["country"], to_float(r["revenue"])) for r in data["countries"][:8]],
                fmt=money,
            ),
            hbar_chart(
                "Top 8 products by revenue",
                "(£)",
                [
                    (r["description"] or r["stock_code"], to_float(r["revenue"]))
                    for r in data["products"][:8]
                ],
                fmt=money,
            ),
        ],
    )

    best = data["segments"][0]
    bq2 = section(
        "BQ-2 Best customers",
        f"{best['segment']}: {number(to_float(best['customers']))} customers bring "
        f"{percent(to_float(best['revenue_share_pct']))} of revenue.",
        [
            hbar_chart(
                "Share of revenue by customer segment (RFM)",
                "(% of revenue)",
                [
                    (
                        f"{r['segment']} ({number(to_float(r['customers']))})",
                        to_float(r["revenue_share_pct"]),
                    )
                    for r in data["segments"]
                ],
                fmt=percent,
            ),
            hbar_chart(
                "Top 10 customers by net revenue",
                "(£, sales minus returns)",
                [
                    (
                        f"Customer {r['customer_id']} ({r['country']})",
                        to_float(r["net_revenue"]),
                    )
                    for r in data["customers"][:10]
                ],
                fmt=money,
            ),
        ],
        "pagebreak",
    )

    bq3 = section(
        "BQ-3 Repeat purchases",
        f"{percent(repeat_rate)} of customers buy more than once; the median time "
        f"to the second order is {median_days:.0f} days.",
        [
            hbar_chart(
                "Repeat customers who return within...",
                "(% of repeat customers)",
                [
                    ("30 days", to_float(second["within_30_days_pct"])),
                    ("90 days", to_float(second["within_90_days_pct"])),
                ],
                fmt=percent,
            ),
            hbar_chart(
                "Days from first to second order",
                "(days)",
                [
                    ("25% buy again within", to_float(second["p25_days"])),
                    ("50% (median)", median_days),
                    ("75% buy again within", to_float(second["p75_days"])),
                ],
            ),
        ],
    )

    top_products = data["cancel_products"][:2]
    top_share = sum(to_float(r["share_pct"]) for r in top_products)
    bq4 = section(
        "BQ-4 Cancellations and returns",
        f"Returns are {percent(overall_returned)} of sales. The two most returned "
        f"products make up {percent(top_share)} of returned value.",
        [
            line_chart(
                "Returned value as share of sales, per month",
                "(%; Jan and Dec 2011 include two orders that were sold and "
                "fully cancelled)",
                [
                    (c["month"].strftime("%b %Y"), to_float(c["returned_pct"]))
                    for c in cancel
                ],
                fmt=lambda v: f"{v:.0f}%",
                partial_last=cancel[-1]["month"] == PARTIAL_MONTH,
                wide=False,
            ),
            hbar_chart(
                "Top 8 products by returned value",
                "(£)",
                [
                    (r["description"] or r["stock_code"], to_float(r["returned_value"]))
                    for r in data["cancel_products"][:8]
                ],
                fmt=money,
            ),
        ],
        "pagebreak",
    )

    season = data["seasonality"]
    ranked = sorted(season, key=lambda r: to_float(r["seasonal_index"]), reverse=True)
    busiest = max(data["weekday"], key=lambda r: to_float(r["share_of_invoices_pct"]))
    bq5 = section(
        "BQ-5 Seasonality",
        f"Strongest months: {ranked[0]['month_name']} (index "
        f"{to_float(ranked[0]['seasonal_index']):.0f}) and {ranked[1]['month_name']} "
        f"(index {to_float(ranked[1]['seasonal_index']):.0f}). Busiest weekday: "
        f"{busiest['weekday']} "
        f"({percent(to_float(busiest['share_of_invoices_pct']))} of invoices).",
        [
            column_chart(
                "Seasonal index by calendar month",
                "(100 = an average month; orange = above average)",
                [(r["month_name"], to_float(r["seasonal_index"])) for r in season],
                reference=100,
            ),
            column_chart(
                "Share of invoices by weekday",
                "(% of all invoices)",
                [
                    (r["weekday"], to_float(r["share_of_invoices_pct"]))
                    for r in data["weekday"]
                ],
                fmt=percent,
            ),
        ],
    )

    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Marlowe &amp; Finch: sales and customer dashboard</title>"
        f"<style>{STYLE}</style></head><body>"
        "<h1>Marlowe &amp; Finch: sales and customer dashboard</h1>"
        '<p class="sub">Answers to the five business questions, from the '
        "PostgreSQL database. Revenue excludes postage, fees, free items and "
        "cancelled invoices.</p>"
        f"<div>{kpis}</div>{bq1}{bq2}{bq3}{bq4}{bq5}"
        "<footer>Data: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine "
        "Learning Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0). "
        f"Generated on {date.today().isoformat()} by marlowe-finch report.</footer>"
        "</body></html>"
    )


def report(sql_dir: Path = SQL_DIR, output_file: Path = OUTPUT_FILE) -> Path:
    """Run the queries against PostgreSQL and write the dashboard."""
    if not (sql_dir / "00_views.sql").exists():
        raise FileNotFoundError(
            f"SQL folder not found: {sql_dir}. Run it from the repository root."
        )
    with psycopg.connect(database_url()) as conn:
        data = collect(conn, sql_dir)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(build_dashboard(data), encoding="utf-8")
    return output_file
