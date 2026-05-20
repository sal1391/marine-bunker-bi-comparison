"""CSV export Blueprint — user-facing download + deterministic parity endpoint."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, Response, request

from bunker_shared.data import filter_data, get_data

from .filters import parse_filters

exports_bp = Blueprint("exports", __name__)


@exports_bp.route("/export.csv")
def export_csv():
    """User-facing download: applies the current dashboard filters."""
    df = filter_data(get_data(), **parse_filters(request))
    csv = df.to_csv(index=False)
    fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
    return Response(
        csv,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@exports_bp.route("/parity/export")
def parity_export():
    """Deterministic CSV endpoint matching the Dash/Django contract.

    Accepts comma-joined params: ``ports=A,B``, ``grades=A,B``, ``segments=A,B``,
    plus ``start=YYYY-MM-DD`` and ``end=YYYY-MM-DD``. All optional.
    """
    df = filter_data(get_data(), **parse_filters(request, parity_mode=True))
    return Response(df.to_csv(index=False), mimetype="text/csv")
