"""Chart builders — time-series LineChart, grade-segment BarChart, and a
custom GridView-based heatmap (Flet has no native heatmap widget)."""
from __future__ import annotations

from datetime import datetime

import flet as ft
import flet_charts as fc
import pandas as pd

from bunker_shared._constants import GRADES, PORTS, SEGMENTS
from bunker_shared.data import by_grade_segment, port_grade_heatmap, timeseries
from bunker_shared.style import COLORS, FONTS, PORT_PALETTE


# Segment palette — three discrete swatches inside the Bloomberg accents
_SEGMENT_COLOR = {
    "Spot":     COLORS["accent"],   # orange
    "Contract": "#1b4dd9",
    "Reseller": "#0a8754",
}


def _downsample(df: pd.DataFrame, *, target: int = 60) -> pd.DataFrame:
    """Resample a long-format (date, port, daily_margin) frame to ~target rows
    per port. Flet's LineChart handles a couple hundred points fine; over that,
    rendering slows noticeably.
    """
    if len(df) == 0 or "date" not in df.columns:
        return df
    n_dates = df["date"].nunique()
    if n_dates <= target:
        return df
    bucket = max(1, n_dates // target)
    df = df.copy()
    df["bucket"] = df["date"].rank(method="dense").astype(int) // bucket
    grouped = (
        df.groupby(["bucket", "port"], observed=True, as_index=False)
        .agg(date=("date", "min"), daily_margin=("daily_margin", "mean"))
    )
    return grouped.sort_values(["date", "port"]).reset_index(drop=True)


def build_timeseries_chart(df: pd.DataFrame) -> fc.LineChart:
    """One LineChartData series per port. X is days-since-epoch (float)."""
    ts = timeseries(df)
    ts = _downsample(ts, target=60)

    series: list[fc.LineChartData] = []
    if len(ts):
        # Map dates → x positions. Use ordinal day count from the earliest date.
        epoch = ts["date"].min()
        ts = ts.copy()
        ts["x"] = (ts["date"] - epoch).dt.days.astype(float)
        all_x = sorted(ts["x"].unique())
        bottom_labels = []
        # Show ~5 evenly spaced x-axis labels
        n_labels = min(5, len(all_x))
        if n_labels:
            step = max(1, len(all_x) // n_labels)
            for x in all_x[::step]:
                date_val = epoch + pd.Timedelta(days=int(x))
                bottom_labels.append(
                    fc.ChartAxisLabel(
                        value=x,
                        label=ft.Text(
                            date_val.strftime("%b %y"),
                            size=9,
                            color=COLORS["muted"],
                            font_family=FONTS["sans"],
                        ),
                    )
                )
    else:
        bottom_labels = []

    for port_name in PORTS:
        sub = ts[ts["port"] == port_name] if len(ts) else ts
        if len(sub) == 0:
            continue
        points = [
            fc.LineChartDataPoint(x=float(row["x"]), y=float(row["daily_margin"]))
            for _, row in sub.iterrows()
        ]
        series.append(
            fc.LineChartData(
                points=points,
                color=PORT_PALETTE.get(port_name, COLORS["accent"]),
                stroke_width=2,
                curved=False,
                point=False,
            )
        )

    chart = fc.LineChart(
        data_series=series,
        bgcolor=COLORS["bg"],
        horizontal_grid_lines=fc.ChartGridLines(
            interval=10000,
            color=COLORS["rule"],
            width=1,
        ),
        bottom_axis=fc.ChartAxis(
            labels=bottom_labels,
            show_labels=True,
            label_size=24,
        ),
        left_axis=fc.ChartAxis(
            labels=[],
            show_labels=True,
            label_size=44,
        ),
        animation=False,
        expand=True,
        height=320,
    )
    return chart


def build_grade_segment_chart(df: pd.DataFrame) -> fc.BarChart:
    """Stacked bar groups: one group per grade, three rods per segment."""
    pivot = by_grade_segment(df)  # index=GRADES, cols=SEGMENTS
    groups: list[fc.BarChartGroup] = []
    max_y = 0.0
    for i, grade in enumerate(GRADES):
        rods = []
        for seg in SEGMENTS:
            val = float(pivot.loc[grade, seg]) if grade in pivot.index else 0.0
            max_y = max(max_y, val)
            rods.append(
                fc.BarChartRod(
                    from_y=0,
                    to_y=val,
                    color=_SEGMENT_COLOR[seg],
                    width=18,
                    border_radius=0,
                )
            )
        groups.append(fc.BarChartGroup(x=i, rods=rods))

    bottom_labels = [
        fc.ChartAxisLabel(
            value=i,
            label=ft.Text(
                grade,
                size=10,
                color=COLORS["ink"],
                font_family=FONTS["sans"],
            ),
        )
        for i, grade in enumerate(GRADES)
    ]

    return fc.BarChart(
        groups=groups,
        bgcolor=COLORS["bg"],
        horizontal_grid_lines=fc.ChartGridLines(
            color=COLORS["rule"], width=1
        ),
        bottom_axis=fc.ChartAxis(labels=bottom_labels, label_size=24),
        left_axis=fc.ChartAxis(labels=[], show_labels=True, label_size=44),
        max_y=max_y * 1.15 if max_y > 0 else 1.0,
        group_alignment=ft.MainAxisAlignment.SPACE_AROUND,
        animation=False,
        expand=True,
        height=300,
    )


def build_grade_segment_legend() -> ft.Row:
    """Three little color swatches for the segment palette."""
    items = []
    for seg in SEGMENTS:
        items.append(
            ft.Row(
                controls=[
                    ft.Container(
                        width=10,
                        height=10,
                        bgcolor=_SEGMENT_COLOR[seg],
                    ),
                    ft.Text(
                        seg,
                        size=9,
                        color=COLORS["muted"],
                        font_family=FONTS["sans"],
                    ),
                ],
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    return ft.Row(controls=items, spacing=14)


# ── Custom heatmap (GridView of colored Containers) ─────────────────────────


def _ramp(value: float, lo: float, hi: float) -> str:
    """Interpolate a value into a soft blue→orange ramp. Returns hex."""
    if hi <= lo:
        return COLORS["bg_alt"]
    t = max(0.0, min(1.0, (value - lo) / (hi - lo)))
    # cool low (light grey) → hot high (orange accent)
    r1, g1, b1 = 0xF4, 0xF4, 0xF2  # bg_alt
    r2, g2, b2 = 0xFA, 0x53, 0x00  # accent
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def build_heatmap(df: pd.DataFrame) -> ft.Column:
    """Render ``port_grade_heatmap`` as a custom GridView-style chart.

    Layout: one corner cell + GRADES header row, then PORTS rows, each
    with their label cell + one colored cell per grade.
    """
    grid = port_grade_heatmap(df)
    flat_vals = grid.values.flatten()
    lo = float(min(flat_vals)) if len(flat_vals) else 0.0
    hi = float(max(flat_vals)) if len(flat_vals) else 1.0

    def _cell_color(v: float) -> str:
        return _ramp(v, lo, hi)

    rows: list[ft.Row] = []

    # Header row: empty corner + one cell per grade
    header_cells: list[ft.Control] = [
        ft.Container(width=80, height=22, bgcolor=COLORS["bg"]),
    ]
    for g in GRADES:
        header_cells.append(
            ft.Container(
                content=ft.Text(
                    g,
                    size=9,
                    weight=ft.FontWeight.W_600,
                    color=COLORS["muted"],
                    font_family=FONTS["sans"],
                ),
                alignment=ft.alignment.Alignment.CENTER,
                width=80,
                height=22,
                bgcolor=COLORS["bg"],
            )
        )
    rows.append(ft.Row(controls=header_cells, spacing=1))

    for port_name in PORTS:
        row_cells: list[ft.Control] = [
            ft.Container(
                content=ft.Text(
                    port_name,
                    size=10,
                    color=COLORS["ink"],
                    font_family=FONTS["sans"],
                ),
                alignment=ft.alignment.Alignment.CENTER_LEFT,
                padding=ft.Padding.only(left=6),
                width=80,
                height=28,
                bgcolor=COLORS["bg"],
            ),
        ]
        for g in GRADES:
            v = float(grid.loc[port_name, g]) if port_name in grid.index else 0.0
            txt_color = COLORS["bg"] if v > (lo + hi) / 2 + (hi - lo) * 0.15 else COLORS["ink"]
            row_cells.append(
                ft.Container(
                    content=ft.Text(
                        f"{v:.1f}",
                        size=9,
                        color=txt_color,
                        font_family=FONTS["sans"],
                    ),
                    alignment=ft.alignment.Alignment.CENTER,
                    width=80,
                    height=28,
                    bgcolor=_cell_color(v),
                )
            )
        rows.append(ft.Row(controls=row_cells, spacing=1))

    return ft.Column(controls=rows, spacing=1)
