"""Aggregate dashboard endpoint — Showcase #3 (asyncio.gather parallelism).

Each compute is CPU-bound (pandas pivots + Plotly figure construction), so we
offload them to threads via ``asyncio.to_thread`` and gather concurrently.
"""
from __future__ import annotations

import asyncio
import json

import plotly.io as pio
from fastapi import APIRouter

from bunker_shared.data import kpis as compute_kpis

from ..chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from ..deps import FilterDep, filtered_dataframe
from ..models import DashboardAggregate, FigureResponse, KPIResponse

router = APIRouter(tags=["api"])


def _kpis_payload(df) -> dict:
    return compute_kpis(df)


def _timeseries_payload(df) -> dict:
    return json.loads(pio.to_json(figure_timeseries(df)))


def _grade_segment_payload(df) -> dict:
    return json.loads(pio.to_json(figure_grade_segment(df)))


def _heatmap_payload(df) -> dict:
    return json.loads(pio.to_json(figure_heatmap(df)))


@router.get(
    "/api/dashboard",
    response_model=DashboardAggregate,
    summary="Aggregate dashboard payload",
    description=(
        "Returns KPIs and all three Plotly figures in a single response. "
        "Computed in parallel via ``asyncio.gather`` + ``asyncio.to_thread``."
    ),
)
async def dashboard_aggregate(fq: FilterDep) -> DashboardAggregate:
    df = filtered_dataframe(fq)
    k, ts, gs, hm = await asyncio.gather(
        asyncio.to_thread(_kpis_payload, df),
        asyncio.to_thread(_timeseries_payload, df),
        asyncio.to_thread(_grade_segment_payload, df),
        asyncio.to_thread(_heatmap_payload, df),
    )
    return DashboardAggregate(
        kpis=KPIResponse(**k),
        timeseries=FigureResponse(data=ts.get("data", []), layout=ts.get("layout", {})),
        grade_segment=FigureResponse(data=gs.get("data", []), layout=gs.get("layout", {})),
        heatmap=FigureResponse(data=hm.get("data", []), layout=hm.get("layout", {})),
    )
