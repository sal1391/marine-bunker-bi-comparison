"""Page-rendering Blueprint: dashboard shell + HTMX HTML partials."""
from __future__ import annotations

import plotly.io as pio
from flask import Blueprint, render_template, request

from bunker_shared._constants import END_DATE, GRADES, PORTS, SEGMENTS, START_DATE
from bunker_shared.data import filter_data, get_data, kpis

from .chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from .filters import kpi_payload, parse_filters, table_rows

views_bp = Blueprint("views", __name__)


def _filtered_df():
    return filter_data(get_data(), **parse_filters(request))


@views_bp.route("/")
def dashboard():
    df = _filtered_df()
    rows_ctx = table_rows(df, page=1)
    return render_template(
        "dashboard.html",
        ports=PORTS,
        grades=GRADES,
        segments=SEGMENTS,
        start_date=START_DATE.isoformat(),
        end_date=END_DATE.isoformat(),
        kpis=kpi_payload(kpis(df)),
        fig_timeseries=pio.to_json(figure_timeseries(df)),
        fig_grade_segment=pio.to_json(figure_grade_segment(df)),
        fig_heatmap=pio.to_json(figure_heatmap(df)),
        rows=rows_ctx["rows"],
        page=rows_ctx["page"],
        pages=rows_ctx["pages"],
        total=rows_ctx["total"],
        has_prev=rows_ctx["has_prev"],
        has_next=rows_ctx["has_next"],
        prev_page=rows_ctx["prev_page"],
        next_page=rows_ctx["next_page"],
        filter_qs=request.query_string.decode("utf-8"),
        tabs=["Overview", "By Port", "By Grade", "Transactions"],
        active_tab="Overview",
    )


# ── HTMX partials ────────────────────────────────────────────────────────────

@views_bp.route("/partial/kpis")
def kpis_partial():
    df = _filtered_df()
    return render_template("partials/kpis.html", kpis=kpi_payload(kpis(df)))


@views_bp.route("/partial/table")
def table_partial():
    df = _filtered_df()
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        page = 1
    # Strip ``page`` from the filter querystring so the pager rebuilds links
    # without duplicating it.
    args = request.args.to_dict(flat=False)
    args.pop("page", None)
    from urllib.parse import urlencode
    filter_qs = urlencode(args, doseq=True)
    ctx = table_rows(df, page=page)
    return render_template("partials/table.html", filter_qs=filter_qs, **ctx)
