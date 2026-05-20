"""Date-range + multi-select filter rail."""
from __future__ import annotations

from dash import html, dcc

from bunker_shared._constants import PORTS, GRADES, SEGMENTS, START_DATE, END_DATE
from bunker_shared.style import COLORS, FONTS


_LABEL_STYLE = {
    "color": COLORS["muted"],
    "fontSize": "9px",
    "textTransform": "uppercase",
    "letterSpacing": "1.2px",
    "fontFamily": FONTS["sans"],
    "marginBottom": "4px",
    "display": "block",
}


def filter_rail() -> html.Div:
    return html.Div(
        style={
            "display": "flex",
            "gap": "14px",
            "padding": "12px 18px",
            "borderBottom": f"1px solid {COLORS['rule']}",
            "alignItems": "end",
            "flexWrap": "wrap",
            "fontFamily": FONTS["sans"],
        },
        children=[
            html.Div([
                html.Label("Date Range", style=_LABEL_STYLE),
                dcc.DatePickerRange(
                    id="f-date-range",
                    min_date_allowed=START_DATE,
                    max_date_allowed=END_DATE,
                    start_date=START_DATE,
                    end_date=END_DATE,
                    display_format="DD MMM YYYY",
                ),
            ]),
            html.Div([
                html.Label("Ports", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-ports",
                    options=[{"label": p, "value": p} for p in PORTS],
                    value=PORTS,
                    multi=True,
                    style={"minWidth": 220, "fontSize": 12},
                ),
            ]),
            html.Div([
                html.Label("Grades", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-grades",
                    options=[{"label": g, "value": g} for g in GRADES],
                    value=GRADES,
                    multi=True,
                    style={"minWidth": 160, "fontSize": 12},
                ),
            ]),
            html.Div([
                html.Label("Segments", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-segments",
                    options=[{"label": s, "value": s} for s in SEGMENTS],
                    value=SEGMENTS,
                    multi=True,
                    style={"minWidth": 180, "fontSize": 12},
                ),
            ]),
        ],
    )
