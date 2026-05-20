"""Dash entrypoint."""
from __future__ import annotations

from datetime import datetime

from dash import Dash, html, dcc, Input, Output, State

from bunker_shared.style import register_template, COLORS, FONTS
from bunker_shared.data import get_data, filter_data, kpis
from bunker_dash.components.header import header_band, subnav
from bunker_dash.components.filters import filter_rail
from bunker_dash.components.kpis import kpi_strip_layout, render_kpis
from bunker_dash.components.charts import figure_timeseries, figure_grade_segment, figure_heatmap
from bunker_dash.components.table import transactions_table, df_to_records


def create_app() -> Dash:
    register_template()
    app = Dash(__name__, title="Bunker — Dash", suppress_callback_exceptions=True)

    app.layout = html.Div(
        style={"background": COLORS["bg"], "minHeight": "100vh"},
        children=[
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
                    html.Div(dcc.Graph(id="chart-heatmap", config={"displayModeBar": False}),
                             style={"background": COLORS["bg"], "padding": "14px 16px"}),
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
    )
    def _update_timeseries(start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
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
    )
    def _update_heatmap(start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        return figure_heatmap(filtered)

    @app.callback(
        Output("bunker-table", "data"),
        Input("f-date-range", "start_date"),
        Input("f-date-range", "end_date"),
        Input("f-ports", "value"),
        Input("f-grades", "value"),
        Input("f-segments", "value"),
    )
    def _update_table(start_date, end_date, ports, grades, segments):
        from datetime import date as _date
        df = get_data()
        dr = None
        if start_date and end_date:
            dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
        filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
        return df_to_records(filtered)

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8006)
