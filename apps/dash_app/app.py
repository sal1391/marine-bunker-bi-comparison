"""Dash entrypoint."""
from __future__ import annotations

import io
from datetime import datetime

import diskcache
from dash import Dash, DiskcacheManager, html, dcc, Input, Output, State
from flask import request, Response

from bunker_shared.style import register_template, COLORS, FONTS
from bunker_shared.data import get_data, filter_data, kpis
from bunker_shared._constants import SEGMENTS
from bunker_dash.components.header import header_band, subnav
from bunker_dash.components.filters import filter_rail
from bunker_dash.components.kpis import kpi_strip_layout, render_kpis
from bunker_dash.components.charts import figure_timeseries, figure_grade_segment, figure_heatmap
from bunker_dash.components.table import transactions_table, df_to_records


def _apply_xfilter(filtered_df, xfilter):
    """Apply the click-driven cross-filter (a {grade, segment_idx} dict)."""
    if not xfilter:
        return filtered_df
    grade = xfilter.get("grade")
    seg_idx = xfilter.get("segment_idx")
    if grade is None:
        return filtered_df
    out = filtered_df[filtered_df["grade"] == grade]
    if seg_idx is not None and seg_idx < len(SEGMENTS):
        out = out[out["customer_segment"] == SEGMENTS[seg_idx]]
    return out


def create_app() -> Dash:
    register_template()
    cache = diskcache.Cache(".cache")
    background_manager = DiskcacheManager(cache)
    app = Dash(
        __name__,
        title="Bunker — Dash",
        suppress_callback_exceptions=True,
        background_callback_manager=background_manager,
    )

    app.layout = html.Div(
        style={"background": COLORS["bg"], "minHeight": "100vh"},
        children=[
            dcc.Store(id="xfilter", data={}),
            header_band(),
            subnav(active="Overview"),
            filter_rail(),
            kpi_strip_layout(),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "2fr 1fr", "gap": "1px", "background": COLORS["rule"]},
                children=[
                    html.Div(dcc.Graph(id="chart-timeseries", config={"displayModeBar": False}),
                             style={"background": COLORS["bg"], "padding": "14px 16px"}),
                    html.Div(id="right-rail", style={"background": COLORS["bg"], "padding": "14px 16px"}),
                ],
            ),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "1px", "background": COLORS["rule"]},
                children=[
                    html.Div(dcc.Graph(id="chart-grade-segment", config={"displayModeBar": False}),
                             style={"background": COLORS["bg"], "padding": "14px 16px"}),
                    html.Div(
                        style={"background": COLORS["bg"], "padding": "14px 16px", "position": "relative"},
                        children=[
                            html.Div(id="heatmap-progress", style={
                                "display": "none",
                                "position": "absolute", "top": "8px", "right": "8px",
                                "background": COLORS["accent"], "color": "#fff",
                                "fontSize": "9px", "letterSpacing": "1px", "textTransform": "uppercase",
                                "padding": "3px 8px",
                                "zIndex": 10,
                            }),
                            dcc.Graph(id="chart-heatmap", config={"displayModeBar": False}),
                        ],
                    ),
                ],
            ),
            html.Div(
                style={"display": "flex", "justifyContent": "flex-end", "padding": "8px 16px"},
                children=[
                    html.Button("Export CSV", id="btn-export", className="bunker-export-btn",
                                style={"background": COLORS["ink"], "color": "#fff", "border": "none",
                                       "padding": "6px 14px", "fontFamily": FONTS["sans"],
                                       "fontSize": "10px", "letterSpacing": "1px",
                                       "textTransform": "uppercase", "cursor": "pointer"}),
                    dcc.Download(id="download-csv"),
                ],
            ),
            html.Div(
                style={"background": COLORS["bg"], "padding": "14px 16px", "borderTop": f"1px solid {COLORS['rule']}"},
                children=[
                    html.Div("Transactions", style={
                        "fontFamily": FONTS["serif"], "fontWeight": 700,
                        "fontSize": "13px", "marginBottom": "10px",
                    }),
                    transactions_table(),
                ],
            ),
        ],
    )

    @app.callback(Output("bunker-clock", "children"), Input("clock-interval", "n_intervals"))
    def _tick(_n):
        return f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}"

    @app.callback(
        Output("bunker-kpis", "children"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
    )
    def _update_kpis(start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        return render_kpis(kpis(filtered))

    @app.callback(
        Output("chart-timeseries", "figure"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
        Input("xfilter", "data"),
    )
    def _update_timeseries(start_date, end_date, ports, grades, segments, xfilter):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        filtered = _apply_xfilter(filtered, xfilter)
        return figure_timeseries(filtered)

    @app.callback(
        Output("chart-grade-segment", "figure"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
    )
    def _update_grade_segment(start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        return figure_grade_segment(filtered)

    @app.callback(
        Output("chart-heatmap", "figure"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
        Input("xfilter", "data"),
        background=True,
        progress=Output("heatmap-progress", "children"),
        running=[(Output("heatmap-progress", "style"),
                  {"display": "block", "position": "absolute", "top": "8px", "right": "8px",
                   "background": COLORS["accent"], "color": "#fff",
                   "fontSize": "9px", "letterSpacing": "1px", "textTransform": "uppercase",
                   "padding": "3px 8px", "zIndex": 10},
                  {"display": "none", "position": "absolute", "top": "8px", "right": "8px"})],
    )
    def _update_heatmap(set_progress, start_date, end_date, ports, grades, segments, xfilter):
        import time
        from datetime import date as _date
        set_progress("Loading…")
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        filtered = _apply_xfilter(filtered, xfilter)
        set_progress("Aggregating…")
        time.sleep(0.3)  # makes the progress visible — demo only
        return figure_heatmap(filtered)

    @app.callback(
        Output("bunker-table", "data"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
        Input("xfilter", "data"),
    )
    def _update_table(start_date, end_date, ports, grades, segments, xfilter):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        filtered = _apply_xfilter(filtered, xfilter)
        return df_to_records(filtered)

    @app.callback(
        Output("xfilter", "data"),
        Input("chart-grade-segment", "clickData"),
        State("xfilter", "data"),
    )
    def _capture_click(click, current):
        current = dict(current or {})
        if click is None:
            return current
        pt = click["points"][0]
        grade = pt["x"]
        segment = pt["curveNumber"]  # 0/1/2 in column order (SEGMENTS index)
        # Toggle: clicking the same bar clears the cross-filter
        if current.get("grade") == grade and current.get("segment_idx") == segment:
            return {}
        return {"grade": grade, "segment_idx": segment}

    @app.callback(
        Output("download-csv", "data"),
        Input("btn-export", "n_clicks"),
        State("f-date-range", "start_date"),
        State("f-date-range", "end_date"),
        State("f-ports", "value"),
        State("f-grades", "value"),
        State("f-segments", "value"),
        prevent_initial_call=True,
    )
    def _export(_n, start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        buf = io.StringIO()
        filtered.to_csv(buf, index=False)
        fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
        return dict(content=buf.getvalue(), filename=fname)

    @app.server.route("/parity/export")
    def _parity_export():
        """Deterministic CSV endpoint for the parity test harness.

        Query params: ports=A,B (comma-separated), grades=A,B, segments=A,B,
        start=YYYY-MM-DD, end=YYYY-MM-DD. All optional.
        """
        from datetime import date as _date
        df = get_data()
        ports_q = request.args.get("ports")
        grades_q = request.args.get("grades")
        segments_q = request.args.get("segments")
        start_q = request.args.get("start")
        end_q = request.args.get("end")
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
        return Response(filtered.to_csv(index=False), mimetype="text/csv")

    return app


if __name__ == "__main__":
    import os
    # Parity harness sets BUNKER_PARITY_MODE=1; disable the reloader so we can
    # cleanly terminate the subprocess (the reloader would otherwise leave a
    # detached child Flask process bound to the port after terminate()).
    _parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    create_app().run(debug=not _parity, port=8006)
