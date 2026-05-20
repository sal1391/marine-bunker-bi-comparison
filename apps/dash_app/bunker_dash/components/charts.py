"""Plotly figure builders for the three core charts."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from bunker_shared.data import timeseries, by_grade_segment, port_grade_heatmap
from bunker_shared.style import (
    PLOTLY_TEMPLATE_NAME, PORT_PALETTE, COLORS, FONTS,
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
    fig.update_traces(line=dict(width=1.4), hovertemplate="%{x|%d %b %Y}<br>$%{y:,.0f}<extra>%{fullData.name}</extra>")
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
