"""HTML dashboard page — Jinja2 template render.

The page is the only HTML the app serves: every interactive update is driven
by JSON fetches against the typed ``/api/*`` endpoints (visible in /docs).
"""
from __future__ import annotations

import plotly.io as pio
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from bunker_shared._constants import END_DATE, GRADES, PORTS, SEGMENTS, START_DATE
from bunker_shared.data import kpis as compute_kpis

from ..chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from ..deps import FilterDep, filtered_dataframe, kpi_payload, table_rows

router = APIRouter(include_in_schema=False)

templates = Jinja2Templates(directory="bunker_fastapi/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, fq: FilterDep) -> HTMLResponse:
    df = filtered_dataframe(fq)
    rows_ctx = table_rows(df, page=1)
    qs = request.url.query
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "ports": PORTS,
            "grades": GRADES,
            "segments": SEGMENTS,
            "start_date": START_DATE.isoformat(),
            "end_date": END_DATE.isoformat(),
            "kpis": kpi_payload(compute_kpis(df)),
            "fig_timeseries": pio.to_json(figure_timeseries(df)),
            "fig_grade_segment": pio.to_json(figure_grade_segment(df)),
            "fig_heatmap": pio.to_json(figure_heatmap(df)),
            "rows": rows_ctx["rows"],
            "page": rows_ctx["page"],
            "pages": rows_ctx["pages"],
            "total": rows_ctx["total"],
            "has_prev": rows_ctx["has_prev"],
            "has_next": rows_ctx["has_next"],
            "prev_page": rows_ctx["prev_page"],
            "next_page": rows_ctx["next_page"],
            "filter_qs": qs,
            "tabs": ["Overview", "By Port", "By Grade", "Transactions"],
            "active_tab": "Overview",
        },
    )
