"""HoloViews / Bokeh figure builders.

Each function returns a HoloViews object so it can be wrapped in
``pn.pane.HoloViews`` or composed via ``+`` / ``*`` in a notebook.
"""
from __future__ import annotations

import holoviews as hv
import numpy as np
import pandas as pd

from bunker_shared._constants import GRADES, PORTS, SEGMENTS
from bunker_shared.data import by_grade_segment, port_grade_heatmap, timeseries
from bunker_shared.style import COLORS, FONTS, PORT_PALETTE


# ── Common HoloViews opts ────────────────────────────────────────────────────
_TITLE_FONT = {
    "title": "13pt",
    "labels": "10pt",
    "xticks": "9pt",
    "yticks": "9pt",
    "legend": "9pt",
}


def figure_timeseries(df: pd.DataFrame) -> hv.Overlay:
    """Overlay of per-port daily-margin curves with a box-select tool."""
    ts = timeseries(df)
    if len(ts) == 0:
        # Empty placeholder — still need a valid chart with the box_select tool
        empty = hv.Curve([], "date", "daily_margin").opts(
            title="Daily Margin by Port", height=320, responsive=True,
            tools=["box_select"], active_tools=["box_select"],
            bgcolor=COLORS["bg"], toolbar="above",
            fontsize=_TITLE_FONT,
        )
        return empty

    curves = []
    for port in sorted(ts["port"].unique()):
        sub = ts[ts["port"] == port]
        color = PORT_PALETTE.get(port, COLORS["ink"])
        curves.append(
            hv.Curve(
                (sub["date"].values, sub["daily_margin"].values),
                kdims=["date"], vdims=["daily_margin"],
                label=str(port),
            ).opts(color=color, line_width=1.4)
        )
    overlay = hv.Overlay(curves).opts(
        title="Daily Margin by Port",
        height=320,
        responsive=True,
        legend_position="bottom",
        bgcolor=COLORS["bg"],
        toolbar="above",
        tools=["box_select"],
        active_tools=["box_select"],
        fontsize=_TITLE_FONT,
        show_grid=True,
        gridstyle={
            "grid_line_color": COLORS["rule"],
            "grid_line_alpha": 1.0,
        },
        xlabel="",
        ylabel="",
    )
    return overlay


def figure_grade_segment(df: pd.DataFrame) -> hv.Bars:
    """Grouped bars: margin by grade × customer segment."""
    pivot = by_grade_segment(df)
    long = pivot.reset_index().melt(
        id_vars="grade", var_name="segment", value_name="margin",
    )
    long["grade"] = pd.Categorical(long["grade"], categories=GRADES, ordered=True)
    long["segment"] = pd.Categorical(long["segment"], categories=SEGMENTS, ordered=True)

    segment_colors = [COLORS["accent"], COLORS["ink"], COLORS["muted"]]
    cmap = {seg: segment_colors[i % 3] for i, seg in enumerate(SEGMENTS)}

    bars = hv.Bars(long, kdims=["grade", "segment"], vdims=["margin"]).opts(
        title="Margin by Grade × Segment",
        height=300,
        responsive=True,
        bgcolor=COLORS["bg"],
        cmap=cmap,
        color="segment",
        toolbar="above",
        fontsize=_TITLE_FONT,
        show_grid=True,
        gridstyle={
            "grid_line_color": COLORS["rule"],
            "grid_line_alpha": 1.0,
        },
        xlabel="",
        ylabel="",
        legend_position="bottom",
    )
    return bars


def figure_heatmap(df: pd.DataFrame) -> hv.HeatMap:
    """Port × grade average margin per MT, diverging colour scale."""
    pivot = port_grade_heatmap(df)
    long = (
        pivot.reset_index()
        .melt(id_vars="port", var_name="grade", value_name="avg_margin")
    )
    long["port"] = pd.Categorical(long["port"], categories=PORTS, ordered=True)
    long["grade"] = pd.Categorical(long["grade"], categories=GRADES, ordered=True)

    z = pivot.values
    abs_max = max(abs(np.nanmin(z)), abs(np.nanmax(z)), 1.0)

    hm = hv.HeatMap(long, kdims=["grade", "port"], vdims=["avg_margin"]).opts(
        title="Avg Margin per MT — Port × Grade",
        height=300,
        responsive=True,
        cmap=[COLORS["down"], "#ffffff", COLORS["up"]],
        symmetric=True,
        clim=(-abs_max, abs_max),
        colorbar=True,
        bgcolor=COLORS["bg"],
        toolbar="above",
        fontsize=_TITLE_FONT,
        xlabel="",
        ylabel="",
    )
    return hm
