"""Plotly figure builders shared with the other apps.

NiceGUI consumes Plotly figures via ``ui.plotly(fig)`` — the figure objects
are byte-identical to those produced for Dash/Flask/FastAPI, only the host
widget differs.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from bunker_shared.data import timeseries, by_grade_segment, port_grade_heatmap
from bunker_shared.style import (
    PLOTLY_TEMPLATE_NAME, PORT_PALETTE, COLORS,
)


def figure_timeseries(df: pd.DataFrame) -> go.Figure:
    ts = timeseries(df)
    if len(ts) == 0:
        return go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    fig = px.line(
        ts, x="date", y="daily_margin", color="port",
        color_discrete_map=PORT_PALETTE,
        template=PLOTLY_TEMPLATE_NAME,
    )
    fig.update_traces(
        line=dict(width=1.4),
        hovertemplate="%{x|%d %b %Y}<br>$%{y:,.0f}<extra>%{fullData.name}</extra>",
    )
    fig.update_layout(
        title="Daily Margin by Port",
        height=320,
        showlegend=True,
        yaxis_title=None,
        xaxis_title=None,
    )
    return fig


def figure_grade_segment(df: pd.DataFrame) -> go.Figure:
    pivot = by_grade_segment(df)
    fig = go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    for i, seg in enumerate(pivot.columns):
        fig.add_bar(
            name=seg,
            x=pivot.index,
            y=pivot[seg],
            marker_color=[COLORS["accent"], COLORS["ink"], COLORS["muted"]][i % 3],
            hovertemplate="%{x} · %{fullData.name}<br>$%{y:,.0f}<extra></extra>",
        )
    fig.update_layout(
        title="Margin by Grade × Segment",
        barmode="group",
        height=300,
        yaxis_title=None,
        xaxis_title=None,
    )
    return fig


def figure_heatmap(df: pd.DataFrame) -> go.Figure:
    pivot = port_grade_heatmap(df)
    colorscale = [
        [0.0, COLORS["down"]],
        [0.5, "#ffffff"],
        [1.0, COLORS["up"]],
    ]
    z = pivot.values
    abs_max = max(abs(z.min()), abs(z.max()), 1.0)
    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=list(pivot.columns),
            y=list(pivot.index),
            colorscale=colorscale,
            zmin=-abs_max,
            zmax=abs_max,
            hovertemplate="%{y} · %{x}<br>Avg $%{z:,.2f}/MT<extra></extra>",
            colorbar=dict(thickness=8, len=0.6, tickfont=dict(size=9, color=COLORS["muted"])),
        ),
        layout={"template": PLOTLY_TEMPLATE_NAME},
    )
    fig.update_layout(
        title="Avg Margin per MT — Port × Grade",
        height=300,
        xaxis=dict(side="top"),
    )
    return fig
