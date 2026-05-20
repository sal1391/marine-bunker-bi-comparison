"""Dash entrypoint."""
from __future__ import annotations

from datetime import datetime

from dash import Dash, html, Input, Output

from bunker_shared.style import register_template, COLORS
from bunker_dash.components.header import header_band, subnav
from bunker_dash.components.filters import filter_rail


def create_app() -> Dash:
    register_template()
    app = Dash(__name__, title="Bunker — Dash", suppress_callback_exceptions=True)

    app.layout = html.Div(
        style={"background": COLORS["bg"], "minHeight": "100vh"},
        children=[
            header_band(),
            subnav(active="Overview"),
            filter_rail(),
            html.Div(id="bunker-body", style={"padding": "0"}),
        ],
    )

    @app.callback(Output("bunker-clock", "children"), Input("clock-interval", "n_intervals"))
    def _tick(_n):
        return f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}"

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8006)
