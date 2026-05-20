"""JSON figure / KPI endpoints — the showcase Blueprint #1 (separation of concerns).

Mounted at ``/api``. Clients fetch JSON and mount via ``Plotly.react``.
"""
from __future__ import annotations

import json

import plotly.io as pio
from flask import Blueprint, Response, jsonify, request

from bunker_shared.data import filter_data, get_data, kpis as compute_kpis

from .chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from .filters import kpi_payload, parse_filters

api_bp = Blueprint("api", __name__)


def _filtered_df():
    return filter_data(get_data(), **parse_filters(request))


def _figure_response(fig) -> Response:
    """Return a Plotly figure as a JSON Response. We go through pio.to_json
    because it handles numpy dtypes and Plotly's encoder quirks."""
    return Response(pio.to_json(fig), mimetype="application/json")


@api_bp.route("/kpis")
def kpis_endpoint():
    df = _filtered_df()
    return jsonify(kpi_payload(compute_kpis(df)))


@api_bp.route("/figure/timeseries")
def fig_timeseries():
    return _figure_response(figure_timeseries(_filtered_df()))


@api_bp.route("/figure/grade-segment")
def fig_grade_segment():
    return _figure_response(figure_grade_segment(_filtered_df()))


@api_bp.route("/figure/heatmap")
def fig_heatmap():
    return _figure_response(figure_heatmap(_filtered_df()))
