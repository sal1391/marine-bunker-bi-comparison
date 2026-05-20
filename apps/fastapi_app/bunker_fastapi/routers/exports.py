"""CSV export endpoints — user-facing download + the parity contract.

The parity endpoint MUST stay byte-identical to the Dash/Django/Flask outputs.
It deliberately accepts comma-joined params (``ports=A,B``) — the same contract
``tests/test_parity.py`` hits.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Query
from fastapi.responses import Response

from bunker_shared.data import filter_data, get_data

from ..deps import FilterDep

router = APIRouter(tags=["exports"])


@router.get(
    "/export.csv",
    response_class=Response,
    summary="Download filtered transactions as CSV",
    responses={200: {"content": {"text/csv": {}}, "description": "Filtered transactions."}},
)
def export_csv(fq: FilterDep) -> Response:
    df = filter_data(get_data(), **fq.to_filter_kwargs())
    csv = df.to_csv(index=False)
    fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
    return Response(
        content=csv,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.get(
    "/parity/export",
    response_class=Response,
    summary="Deterministic parity CSV (used by tests/test_parity.py)",
    description=(
        "Accepts comma-joined params: ``ports=A,B``, ``grades=A,B``, "
        "``segments=A,B``, plus ``start=YYYY-MM-DD`` / ``end=YYYY-MM-DD``."
    ),
    responses={200: {"content": {"text/csv": {}}, "description": "Filtered transactions."}},
)
def parity_export(
    ports: Annotated[Optional[str], Query(description="Comma-joined ports.")] = None,
    grades: Annotated[Optional[str], Query(description="Comma-joined grades.")] = None,
    segments: Annotated[Optional[str], Query(description="Comma-joined segments.")] = None,
    start: Annotated[Optional[date], Query(description="Inclusive start date.")] = None,
    end: Annotated[Optional[date], Query(description="Inclusive end date.")] = None,
) -> Response:
    dr: tuple[date, date] | None = None
    if start and end:
        dr = (start, end)
    filtered = filter_data(
        get_data(),
        date_range=dr,
        ports=ports.split(",") if ports else None,
        grades=grades.split(",") if grades else None,
        segments=segments.split(",") if segments else None,
    )
    return Response(content=filtered.to_csv(index=False), media_type="text/csv")
