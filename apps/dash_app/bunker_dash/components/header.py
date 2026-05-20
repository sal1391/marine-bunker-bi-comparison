"""Top header band + sub-nav. Layout-only — no callbacks."""
from __future__ import annotations

from dash import html, dcc

from bunker_shared.style import COLORS, FONTS


def header_band() -> html.Div:
    return html.Div(
        style={
            "background": COLORS["header_bg"],
            "color": "#fff",
            "padding": "10px 18px",
            "display": "flex",
            "justifyContent": "space-between",
            "alignItems": "center",
            "borderBottom": f"3px solid {COLORS['accent']}",
        },
        children=[
            html.Div(
                style={"display": "flex", "alignItems": "baseline", "gap": "14px"},
                children=[
                    html.Span("Bunker", style={
                        "fontFamily": FONTS["serif"],
                        "fontWeight": 900,
                        "fontSize": "18px",
                        "letterSpacing": "-0.5px",
                    }),
                    html.Span("Margin Monitor", style={
                        "color": "#bbb",
                        "fontSize": "11px",
                        "letterSpacing": "1px",
                        "textTransform": "uppercase",
                    }),
                ],
            ),
            html.Div(id="bunker-clock", style={
                "color": "#999",
                "fontSize": "10px",
                "letterSpacing": "0.5px",
                "fontFamily": FONTS["sans"],
                "fontVariantNumeric": "tabular-nums",
            }),
            dcc.Interval(id="clock-interval", interval=1000, n_intervals=0),
        ],
    )


def subnav(active: str = "Overview") -> html.Div:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]
    return html.Div(
        style={
            "background": COLORS["bg_alt"],
            "borderBottom": f"1px solid {COLORS['rule']}",
            "padding": "6px 18px",
            "display": "flex",
            "gap": "18px",
            "fontSize": "10px",
            "letterSpacing": "1px",
            "textTransform": "uppercase",
            "color": COLORS["muted"],
            "fontFamily": FONTS["sans"],
        },
        children=[
            html.Span(
                t,
                style={
                    "color": COLORS["ink"] if t == active else COLORS["muted"],
                    "fontWeight": 700 if t == active else 400,
                    "borderBottom": f"2px solid {COLORS['accent']}" if t == active else "none",
                    "paddingBottom": "4px",
                },
            )
            for t in tabs
        ],
    )
