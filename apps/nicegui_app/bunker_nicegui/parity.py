"""Deterministic ``/parity/export`` route mounted on NiceGUI's FastAPI app.

NiceGUI's ``app`` object is a FastAPI subclass, so any plain ``@app.get(...)``
route is reachable on the same port the UI is bound to.
"""
from __future__ import annotations

from datetime import date as _date

from fastapi import Request, Response
from nicegui import app as nicegui_app

from bunker_shared.data import get_data, filter_data


def register() -> None:
    """Attach ``/parity/export`` to NiceGUI's underlying FastAPI app."""

    @nicegui_app.get("/parity/export")
    def _parity_export(request: Request) -> Response:
        df = get_data()
        q = request.query_params
        ports_q = q.get("ports")
        grades_q = q.get("grades")
        segments_q = q.get("segments")
        start_q = q.get("start")
        end_q = q.get("end")
        dr = None
        if start_q and end_q:
            dr = (_date.fromisoformat(start_q), _date.fromisoformat(end_q))
        filtered = filter_data(
            df,
            date_range=dr,
            ports=ports_q.split(",") if ports_q else None,
            grades=grades_q.split(",") if grades_q else None,
            segments=segments_q.split(",") if segments_q else None,
        )
        return Response(filtered.to_csv(index=False), media_type="text/csv")
