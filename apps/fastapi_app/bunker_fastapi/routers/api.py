"""Typed JSON endpoints — every response model surfaces in Swagger UI at /docs."""
from __future__ import annotations

import json
from typing import Annotated

import plotly.io as pio
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from bunker_shared.data import kpis as compute_kpis

from ..chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from ..deps import FilterDep, filtered_dataframe, kpi_payload, table_rows
from ..models import (
    FigureResponse,
    KPICard,
    KPIResponse,
    TableResponse,
)

router = APIRouter(prefix="/api", tags=["api"])


def _figure_json(fig) -> JSONResponse:
    """Serialise a Plotly figure through ``plotly.io.to_json``.

    Plotly's encoder handles numpy / category dtypes that ``json.dumps`` would
    choke on. We then re-parse so FastAPI can re-emit through its own encoder
    (small overhead, but it keeps response shape consistent with /docs).
    """
    return JSONResponse(content=json.loads(pio.to_json(fig)))


@router.get(
    "/kpis",
    response_model=KPIResponse,
    summary="Raw KPI numbers",
    description="Returns the seven-key KPI dict computed against the filtered dataset.",
)
def kpis_endpoint(fq: FilterDep) -> KPIResponse:
    df = filtered_dataframe(fq)
    k = compute_kpis(df)
    return KPIResponse(**k)


@router.get(
    "/kpis/cards",
    response_model=list[KPICard],
    summary="Pre-formatted KPI cards",
    description="Returns four UI-ready KPI cards (label, value, arrow, delta_pct).",
)
def kpi_cards(fq: FilterDep) -> list[KPICard]:
    df = filtered_dataframe(fq)
    return [KPICard(**c) for c in kpi_payload(compute_kpis(df))]


@router.get(
    "/figure/timeseries",
    response_model=FigureResponse,
    summary="Daily margin by port — Plotly figure JSON",
)
def fig_timeseries(fq: FilterDep) -> JSONResponse:
    return _figure_json(figure_timeseries(filtered_dataframe(fq)))


@router.get(
    "/figure/grade-segment",
    response_model=FigureResponse,
    summary="Margin by grade x segment — Plotly figure JSON",
)
def fig_grade_segment(fq: FilterDep) -> JSONResponse:
    return _figure_json(figure_grade_segment(filtered_dataframe(fq)))


@router.get(
    "/figure/heatmap",
    response_model=FigureResponse,
    summary="Avg margin per MT, port x grade — Plotly figure JSON",
)
def fig_heatmap(fq: FilterDep) -> JSONResponse:
    return _figure_json(figure_heatmap(filtered_dataframe(fq)))


@router.get(
    "/table",
    response_model=TableResponse,
    summary="Paginated transactions",
    description="25 rows per page. Sorted by (date, port, grade) — same order as the underlying parquet.",
)
def table(
    fq: FilterDep,
    page: Annotated[int, Query(ge=1, description="1-indexed page number.")] = 1,
) -> TableResponse:
    df = filtered_dataframe(fq)
    ctx = table_rows(df, page=page)
    # Drop the *_raw float we use for CSS coloring — it's not part of the schema.
    rows = [{k: v for k, v in r.items() if k != "margin_per_mt_raw"} for r in ctx["rows"]]
    return TableResponse(
        rows=rows,
        page=ctx["page"],
        pages=ctx["pages"],
        total=ctx["total"],
        has_prev=ctx["has_prev"],
        has_next=ctx["has_next"],
        prev_page=ctx["prev_page"],
        next_page=ctx["next_page"],
    )
