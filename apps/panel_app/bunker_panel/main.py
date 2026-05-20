"""Build the Panel dashboard.

Layout (top → bottom):
  1. Header band (HTML pane, ink black + accent rule)
  2. Sub-nav (HTML pane)
  3. Filter rail (Panel widgets)
  4. KPI strip (HTML pane, reactive)
  5. Two-column grid: timeseries (HoloViews) + KPI sidebar
  6. Two-column grid: grade × segment bars + port × grade heatmap
  7. Export button (CSV download)
  8. Transactions table (Tabulator), filtered by the timeseries box-select
"""
from __future__ import annotations

import io
from datetime import date as _date
from datetime import datetime
from pathlib import Path

import holoviews as hv
import pandas as pd
import panel as pn
from holoviews import streams

from bunker_shared.data import filter_data, get_data, kpis
from bunker_shared.style import COLORS, FONTS

from .charts import figure_grade_segment, figure_heatmap, figure_timeseries
from .filters import FilterRail, build_filter_rail
from .kpis import kpi_pane, render_kpis_html
from .parity import ParityHandler  # re-exported for app.py
from .table import build_table, update_table

__all__ = ["build_dashboard", "ParityHandler"]


# Load the shared CSS once at import time
_CSS_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent
    / "shared"
    / "bunker_shared"
    / "assets"
    / "bunker.css"
)
if _CSS_PATH.exists():
    pn.config.raw_css.append(_CSS_PATH.read_text(encoding="utf-8"))


def _header_html() -> str:
    return f"""
    <div style="background:{COLORS['header_bg']}; color:#fff;
                padding:10px 18px; display:flex;
                justify-content:space-between; align-items:center;
                border-bottom:3px solid {COLORS['accent']};">
      <div style="display:flex; align-items:baseline; gap:14px;">
        <span style="font-family:{FONTS['serif']}; font-weight:900;
                     font-size:18px; letter-spacing:-0.5px;">Bunker</span>
        <span style="color:#bbb; font-size:11px; letter-spacing:1px;
                     text-transform:uppercase;">Margin Monitor — Panel</span>
      </div>
      <div style="color:#999; font-size:10px; letter-spacing:0.5px;
                  font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;">
        LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}
      </div>
    </div>
    """


def _subnav_html(active: str = "Overview") -> str:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]
    items = []
    accent = COLORS["accent"]
    ink = COLORS["ink"]
    muted = COLORS["muted"]
    for tab in tabs:
        is_active = tab == active
        color = ink if is_active else muted
        weight = 700 if is_active else 400
        border = f"2px solid {accent}" if is_active else "none"
        items.append(
            f"<span style='color:{color};"
            f" font-weight:{weight};"
            f" border-bottom:{border};"
            f" padding-bottom:4px;'>{tab}</span>"
        )
    return (
        f"<div style='background:{COLORS['bg_alt']};"
        f" border-bottom:1px solid {COLORS['rule']};"
        f" padding:6px 18px; display:flex; gap:18px;"
        f" font-size:10px; letter-spacing:1px; text-transform:uppercase;"
        f" color:{COLORS['muted']}; font-family:{FONTS['sans']};'>"
        f"{''.join(items)}</div>"
    )


def _section_title(text: str) -> pn.pane.HTML:
    return pn.pane.HTML(
        f"<div style='font-family:{FONTS['serif']}; font-weight:700;"
        f" font-size:13px; margin:0 0 10px 0;'>{text}</div>",
        margin=(8, 0, 0, 0),
    )


def _filtered_dataframe(
    date_range: tuple[_date, _date] | tuple[datetime, datetime] | None,
    ports: list[str],
    grades: list[str],
    segments: list[str],
) -> pd.DataFrame:
    df = get_data()
    dr = None
    if date_range is not None:
        start, end = date_range
        if isinstance(start, datetime):
            start = start.date()
        if isinstance(end, datetime):
            end = end.date()
        dr = (start, end)
    return filter_data(
        df, date_range=dr, ports=ports, grades=grades, segments=segments
    )


def build_dashboard() -> pn.viewable.Viewable:
    """Construct the Panel dashboard layout. Returns a servable Panel object."""
    rail: FilterRail = build_filter_rail()

    # ── Reactive KPI strip ──────────────────────────────────────────────────
    kpi_html = kpi_pane()

    @pn.depends(
        rail.date_range.param.value,
        rail.ports.param.value,
        rail.grades.param.value,
        rail.segments.param.value,
        watch=True,
    )
    def _refresh_kpis(date_range, ports, grades, segments):
        filtered = _filtered_dataframe(date_range, ports, grades, segments)
        kpi_html.object = render_kpis_html(kpis(filtered))

    # initial render
    _refresh_kpis(
        rail.date_range.value,
        rail.ports.value,
        rail.grades.value,
        rail.segments.value,
    )

    # ── Timeseries chart with a BoundsXY stream for box-select ─────────────
    # We construct a single HoloViews object up-front so the stream has a
    # stable ``source``. Subsequent filter changes re-render via DynamicMap.
    def _ts_callback(date_range, ports, grades, segments):
        return figure_timeseries(
            _filtered_dataframe(date_range, ports, grades, segments)
        )

    ts_dmap = hv.DynamicMap(
        pn.bind(
            _ts_callback,
            rail.date_range,
            rail.ports,
            rail.grades,
            rail.segments,
        )
    )

    bounds_stream = streams.BoundsXY(source=ts_dmap, bounds=None)

    ts_pane = pn.pane.HoloViews(ts_dmap, sizing_mode="stretch_width")

    # ── Grade × segment + heatmap, also reactive ───────────────────────────
    @pn.depends(
        rail.date_range.param.value,
        rail.ports.param.value,
        rail.grades.param.value,
        rail.segments.param.value,
    )
    def grade_segment_pane(date_range, ports, grades, segments):
        return figure_grade_segment(
            _filtered_dataframe(date_range, ports, grades, segments)
        )

    @pn.depends(
        rail.date_range.param.value,
        rail.ports.param.value,
        rail.grades.param.value,
        rail.segments.param.value,
    )
    def heatmap_pane(date_range, ports, grades, segments):
        return figure_heatmap(
            _filtered_dataframe(date_range, ports, grades, segments)
        )

    gs_holoviews = pn.pane.HoloViews(grade_segment_pane, sizing_mode="stretch_width")
    hm_holoviews = pn.pane.HoloViews(heatmap_pane, sizing_mode="stretch_width")

    # ── Transactions table, filtered by box-select bounds stream ───────────
    # Start with the unfiltered slice so the first render shows data
    initial_filtered = _filtered_dataframe(
        rail.date_range.value,
        rail.ports.value,
        rail.grades.value,
        rail.segments.value,
    )
    table_widget = build_table(initial_filtered.head(500))

    def _refresh_table(
        date_range=None,
        ports=None,
        grades=None,
        segments=None,
        bounds=None,
    ):
        df = _filtered_dataframe(
            date_range if date_range is not None else rail.date_range.value,
            ports if ports is not None else rail.ports.value,
            grades if grades is not None else rail.grades.value,
            segments if segments is not None else rail.segments.value,
        )
        if bounds:
            try:
                x0, _y0, x1, _y1 = bounds
                lo = pd.to_datetime(x0, unit="ms") if isinstance(x0, (int, float)) else pd.to_datetime(x0)
                hi = pd.to_datetime(x1, unit="ms") if isinstance(x1, (int, float)) else pd.to_datetime(x1)
                df = df[(df["date"] >= lo) & (df["date"] <= hi)]
            except Exception:  # noqa: BLE001 - swallow bad bounds gracefully
                pass
        update_table(table_widget, df.head(500))

    # Wire filter widgets → table
    rail.date_range.param.watch(
        lambda evt: _refresh_table(date_range=evt.new), "value"
    )
    rail.ports.param.watch(
        lambda evt: _refresh_table(ports=evt.new), "value"
    )
    rail.grades.param.watch(
        lambda evt: _refresh_table(grades=evt.new), "value"
    )
    rail.segments.param.watch(
        lambda evt: _refresh_table(segments=evt.new), "value"
    )
    # Wire HoloViews box-select stream → table
    bounds_stream.param.watch(
        lambda evt: _refresh_table(bounds=evt.new), "bounds"
    )

    # ── Export button ───────────────────────────────────────────────────────
    def _export_callback():
        df = _filtered_dataframe(
            rail.date_range.value,
            rail.ports.value,
            rail.grades.value,
            rail.segments.value,
        )
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        buf.seek(0)
        return io.BytesIO(buf.getvalue().encode("utf-8"))

    export_button = pn.widgets.FileDownload(
        callback=_export_callback,
        filename="bunker_filtered.csv",
        button_type="primary",
        label="Export CSV",
        align="end",
        styles={
            "background": COLORS["ink"],
            "color": "#fff",
            "font-family": FONTS["sans"],
            "font-size": "10px",
            "letter-spacing": "1px",
            "text-transform": "uppercase",
        },
        width=140,
    )

    # ── Assembly ────────────────────────────────────────────────────────────
    return pn.Column(
        pn.pane.HTML(_header_html(), margin=0, sizing_mode="stretch_width"),
        pn.pane.HTML(_subnav_html(), margin=0, sizing_mode="stretch_width"),
        rail.layout,
        kpi_html,
        pn.Row(
            ts_pane,
            sizing_mode="stretch_width",
            styles={"padding": "14px 16px",
                    "border-bottom": f"1px solid {COLORS['rule']}"},
        ),
        pn.Row(
            pn.Column(gs_holoviews, sizing_mode="stretch_width",
                      styles={"padding": "14px 16px"}),
            pn.Column(hm_holoviews, sizing_mode="stretch_width",
                      styles={"padding": "14px 16px"}),
            sizing_mode="stretch_width",
        ),
        pn.Row(
            pn.layout.HSpacer(),
            export_button,
            styles={"padding": "8px 16px"},
            sizing_mode="stretch_width",
        ),
        pn.Column(
            _section_title("Transactions"),
            table_widget,
            sizing_mode="stretch_width",
            styles={"padding": "14px 16px",
                    "border-top": f"1px solid {COLORS['rule']}"},
        ),
        sizing_mode="stretch_width",
        styles={"background": COLORS["bg"]},
    )
