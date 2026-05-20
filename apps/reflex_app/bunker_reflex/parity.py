"""Starlette sidecar mounted on Reflex's backend via ``api_transformer``.

The parity test hits ``http://127.0.0.1:8505/parity/export`` (the backend
port — see ``rxconfig.py``). The bytes we emit must be byte-identical to
``bunker_shared.filter_data(...).to_csv(index=False)``.

We use Starlette directly rather than FastAPI because Reflex bundles
Starlette as a runtime dep, and ``rx.App(api_transformer=...)`` accepts any
``Starlette`` instance.
"""
from __future__ import annotations

from datetime import date as _date

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response, PlainTextResponse
from starlette.routing import Route

from bunker_shared.data import get_data, filter_data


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
        try:
            dr = (_date.fromisoformat(start_q), _date.fromisoformat(end_q))
        except ValueError:
            dr = None
    filtered = filter_data(
        df,
        date_range=dr,
        ports=ports_q.split(",") if ports_q else None,
        grades=grades_q.split(",") if grades_q else None,
        segments=segments_q.split(",") if segments_q else None,
    )
    return Response(filtered.to_csv(index=False), media_type="text/csv")


def _root_ok(request: Request) -> Response:
    """Cheap liveness probe — the parity test polls ``/`` before
    hitting ``/parity/export``."""
    return PlainTextResponse("ok")


def build_fastapi() -> Starlette:
    """Build the Starlette app passed to ``rx.App(api_transformer=...)``.

    Named ``build_fastapi`` for compat with prior plan documentation; the
    object returned is a plain Starlette ASGI app, which Reflex accepts.
    """
    return Starlette(
        routes=[
            Route("/parity/export", _parity_export),
            Route("/", _root_ok),
        ],
    )
