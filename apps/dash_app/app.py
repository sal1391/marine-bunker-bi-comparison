"""Dash entrypoint: `uv run python app.py`."""
from __future__ import annotations

from dash import Dash, html

from bunker_shared.data import get_data
from bunker_shared.style import register_template


def create_app() -> Dash:
    register_template()
    app = Dash(__name__, title="Bunker — Dash")
    df = get_data()
    app.layout = html.Div(
        f"Bunker Dash — loaded {len(df)} transactions",
        style={"fontFamily": "Inter, sans-serif", "padding": 20},
    )
    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8006)
