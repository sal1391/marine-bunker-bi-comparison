"""Top-level UI assembly — header, sub-nav, filter rail, KPIs, charts, table."""
from __future__ import annotations

import io
from datetime import date as _date, datetime

from nicegui import ui

from bunker_shared._constants import PORTS, GRADES, SEGMENTS
from bunker_shared.data import get_data, filter_data, kpis
from bunker_shared.style import COLORS, FONTS, register_template

from .charts import figure_timeseries, figure_grade_segment, figure_heatmap
from .filters import filter_rail
from .kpis import render_kpis
from .state import FilterState
from .table import df_to_rows, transactions_table


def _parse_date(value: str | None) -> _date | None:
    if not value:
        return None
    try:
        return _date.fromisoformat(value[:10])
    except ValueError:
        return None


def _filtered_df(state: FilterState):
    df = get_data()
    dr = None
    start = _parse_date(state.start_date)
    end = _parse_date(state.end_date)
    if start and end:
        dr = (start, end)
    out = filter_data(
        df,
        date_range=dr,
        ports=list(state.ports) if state.ports is not None else None,
        grades=list(state.grades) if state.grades is not None else None,
        segments=list(state.segments) if state.segments is not None else None,
    )
    if state.drill_port:
        out = out[out["port"] == state.drill_port]
    if state.drill_grade:
        out = out[out["grade"] == state.drill_grade]
    return out.reset_index(drop=True)


def _header_band(state: FilterState) -> None:
    with ui.row().style(
        f"background:{COLORS['header_bg']}; color:#fff; padding:10px 18px; "
        f"display:flex; justify-content:space-between; align-items:center; "
        f"border-bottom:3px solid {COLORS['accent']}; margin:0; width:100%;"
    ):
        with ui.row().style("display:flex; align-items:baseline; gap:14px;"):
            ui.label("Bunker").style(
                f"font-family:{FONTS['serif']}; font-weight:900; "
                f"font-size:18px; letter-spacing:-0.5px; color:#fff;"
            )
            ui.label("Margin Monitor").style(
                "color:#bbb; font-size:11px; letter-spacing:1px; "
                "text-transform:uppercase;"
            )
        ui.label().style(
            f"color:#999; font-size:10px; letter-spacing:0.5px; "
            f"font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;"
        ).bind_text_from(state, 'clock')


def _subnav(active: str = "Overview") -> None:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]
    with ui.row().style(
        f"background:{COLORS['bg_alt']}; border-bottom:1px solid {COLORS['rule']}; "
        f"padding:6px 18px; display:flex; gap:18px; font-size:10px; "
        f"letter-spacing:1px; text-transform:uppercase; color:{COLORS['muted']}; "
        f"font-family:{FONTS['sans']}; margin:0; width:100%;"
    ):
        for t in tabs:
            style = (
                f"color:{COLORS['ink']}; font-weight:700; "
                f"border-bottom:2px solid {COLORS['accent']}; padding-bottom:4px;"
                if t == active
                else f"color:{COLORS['muted']}; padding-bottom:4px;"
            )
            ui.label(t).style(style)


def _build_page() -> None:
    """Construct the per-session page. One ``FilterState`` per visitor."""
    state = FilterState()
    state.tick_clock()

    # ── Page chrome ──────────────────────────────────────────────────────
    ui.query('body').style(f"background:{COLORS['bg']}; margin:0;")
    ui.query('.nicegui-content').style("padding:0; gap:0; max-width:none;")

    _header_band(state)
    _subnav(active="Overview")

    # Live clock — updates every second via ui.timer + bound label
    ui.timer(1.0, state.tick_clock)

    # ── Filter rail ──────────────────────────────────────────────────────
    def _on_filter_change():
        # Bump version so every @ui.refreshable region re-runs
        kpi_strip.refresh()
        chart_timeseries.refresh()
        chart_grade_segment.refresh()
        chart_heatmap.refresh()
        drill_label.refresh()
        tx_table.refresh()

    filter_rail(state, _on_filter_change)

    # ── KPI strip ────────────────────────────────────────────────────────
    @ui.refreshable
    def kpi_strip() -> None:
        df = _filtered_df(state)
        k = kpis(df)
        with ui.row().style(
            f"display:grid; grid-template-columns:repeat(4, 1fr); gap:0; "
            f"background:{COLORS['rule']}; border-bottom:1px solid {COLORS['rule']}; "
            f"width:100%; margin:0;"
        ):
            render_kpis(k)

    kpi_strip()

    # ── Drill-in status bar (shown when heatmap cross-filter is active) ──
    @ui.refreshable
    def drill_label() -> None:
        if not (state.drill_port or state.drill_grade):
            return
        with ui.row().style(
            f"padding:6px 18px; background:{COLORS['bg_alt']}; "
            f"border-bottom:1px solid {COLORS['rule']}; align-items:center; "
            f"gap:10px; font-family:{FONTS['sans']}; font-size:10px; "
            f"text-transform:uppercase; letter-spacing:1px; color:{COLORS['muted']};"
        ):
            ui.label("Drill-in:").style(f"color:{COLORS['muted']};")
            tag = " · ".join(
                x for x in (state.drill_port, state.drill_grade) if x
            )
            ui.label(tag).style(
                f"color:{COLORS['ink']}; font-weight:700;"
            )
            ui.button(
                "Clear",
                on_click=lambda: (state.clear_drill(), _on_filter_change()),
            ).props('flat dense').style(
                f"font-size:10px; color:{COLORS['accent']};"
            )

    drill_label()

    # ── Charts row 1: timeseries + heatmap drill controls ────────────────
    with ui.row().style(
        f"display:grid; grid-template-columns:2fr 1fr; gap:1px; "
        f"background:{COLORS['rule']}; width:100%; margin:0;"
    ):
        with ui.column().style(
            f"background:{COLORS['bg']}; padding:14px 16px; gap:0;"
        ):
            @ui.refreshable
            def chart_timeseries() -> None:
                df = _filtered_df(state)
                ui.plotly(figure_timeseries(df)) \
                    .classes('w-full') \
                    .style("height:340px;")
            chart_timeseries()

        # Right rail: heatmap drill-in dropdowns (secondary cross-filter UI)
        with ui.column().style(
            f"background:{COLORS['bg']}; padding:14px 16px; gap:8px;"
        ):
            ui.label("Drill into Port × Grade").style(
                f"font-family:{FONTS['serif']}; font-weight:700; "
                f"font-size:13px; margin-bottom:4px;"
            )
            ui.label("Click a heatmap cell — or use these selectors.").style(
                f"color:{COLORS['muted']}; font-size:10px; "
                f"text-transform:uppercase; letter-spacing:1px; "
                f"font-family:{FONTS['sans']};"
            )

            def _apply_drill(_=None):
                state.bump()
                _on_filter_change()

            ui.select(
                options=[None] + list(PORTS),
                value=state.drill_port,
                label='Port',
                on_change=_apply_drill,
            ).props('dense outlined clearable') \
                .style("min-width:200px;") \
                .bind_value(state, 'drill_port')

            ui.select(
                options=[None] + list(GRADES),
                value=state.drill_grade,
                label='Grade',
                on_change=_apply_drill,
            ).props('dense outlined clearable') \
                .style("min-width:200px;") \
                .bind_value(state, 'drill_grade')

    # ── Charts row 2: bar + heatmap ──────────────────────────────────────
    with ui.row().style(
        f"display:grid; grid-template-columns:1fr 1fr; gap:1px; "
        f"background:{COLORS['rule']}; width:100%; margin:0;"
    ):
        with ui.column().style(
            f"background:{COLORS['bg']}; padding:14px 16px; gap:0;"
        ):
            @ui.refreshable
            def chart_grade_segment() -> None:
                df = _filtered_df(state)
                ui.plotly(figure_grade_segment(df)) \
                    .classes('w-full') \
                    .style("height:320px;")
            chart_grade_segment()

        with ui.column().style(
            f"background:{COLORS['bg']}; padding:14px 16px; gap:0;"
        ):
            @ui.refreshable
            def chart_heatmap() -> None:
                df = _filtered_df(state)
                fig = figure_heatmap(df)
                plot = ui.plotly(fig).classes('w-full').style("height:320px;")

                def _on_heatmap_click(e):
                    # e.args carries Plotly's clickData; pluck port+grade off.
                    try:
                        pt = e.args['points'][0]
                        clicked_grade = pt.get('x')
                        clicked_port = pt.get('y')
                    except (KeyError, IndexError, TypeError):
                        return
                    # Toggle: clicking the same cell clears the cross-filter
                    if (state.drill_port == clicked_port
                            and state.drill_grade == clicked_grade):
                        state.clear_drill()
                    else:
                        state.drill_port = clicked_port
                        state.drill_grade = clicked_grade
                        state.bump()
                    _on_filter_change()

                plot.on('plotly_click', _on_heatmap_click)
            chart_heatmap()

    # ── Export bar ───────────────────────────────────────────────────────
    def _export_csv():
        df = _filtered_df(state)
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
        ui.download(buf.getvalue().encode("utf-8"), fname)

    with ui.row().style(
        f"display:flex; justify-content:flex-end; padding:8px 16px; "
        f"background:{COLORS['bg']}; width:100%; margin:0;"
    ):
        ui.button("Export CSV", on_click=_export_csv) \
            .props('dense unelevated') \
            .style(
                f"background:{COLORS['ink']}; color:#fff; "
                f"padding:6px 14px; font-family:{FONTS['sans']}; "
                f"font-size:10px; letter-spacing:1px; "
                f"text-transform:uppercase; border-radius:0;"
            )

    # ── Transactions table ───────────────────────────────────────────────
    with ui.column().style(
        f"background:{COLORS['bg']}; padding:14px 16px; "
        f"border-top:1px solid {COLORS['rule']}; width:100%; margin:0; gap:8px;"
    ):
        ui.label("Transactions").style(
            f"font-family:{FONTS['serif']}; font-weight:700; "
            f"font-size:13px; margin-bottom:6px;"
        )

        @ui.refreshable
        def tx_table() -> None:
            df = _filtered_df(state)
            rows = df_to_rows(df)
            # Add a stable row_key (table requires unique ids)
            for i, r in enumerate(rows):
                r["__idx"] = i
            transactions_table(rows)

        tx_table()


def build_ui() -> None:
    """Register the dashboard as the root page.

    NiceGUI 3.x runs in "page decorator" mode — each new tab/session gets a
    fresh call to the page function so per-user state is isolated.
    """
    register_template()
    ui.page('/')(_build_page)
