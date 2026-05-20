"""KPI card strip — driven by the filter rail."""
from __future__ import annotations

from dash import html

from bunker_shared.style import COLORS, FONTS


def _delta_class(pct: float) -> tuple[str, str]:
    """Return (arrow_glyph, color)."""
    if pct > 0.05:
        return ("▲", COLORS["up"])
    if pct < -0.05:
        return ("▼", COLORS["down"])
    return ("—", COLORS["muted"])


def _format_number(value: float, *, mode: str) -> str:
    if mode == "volume":
        return f"{value:,.0f}"
    if mode == "money":
        return f"${value/1_000_000:,.2f}M" if abs(value) >= 1_000_000 else f"${value:,.0f}"
    if mode == "per_mt":
        return f"${value:,.2f}"
    if mode == "int":
        return f"{int(value):,}"
    return str(value)


def kpi_card(label: str, value: str, delta_pct: float, unit: str = "") -> html.Div:
    arrow, color = _delta_class(delta_pct)
    return html.Div(
        style={"background": COLORS["bg"], "padding": "14px 16px"},
        children=[
            html.Div(label, style={
                "color": COLORS["muted"], "fontSize": "9px",
                "textTransform": "uppercase", "letterSpacing": "1.2px",
                "fontFamily": FONTS["sans"],
            }),
            html.Div([
                html.Span(value, style={
                    "fontSize": "22px", "fontWeight": 700,
                    "letterSpacing": "-0.5px", "fontFamily": FONTS["sans"],
                    "fontVariantNumeric": "tabular-nums",
                }),
                html.Span(
                    f" {unit}" if unit else "",
                    style={"fontSize": "10px", "color": COLORS["muted"], "fontWeight": 400},
                ),
            ], style={"marginTop": "2px"}),
            html.Div(f"{arrow} {delta_pct:+.1f}%", style={
                "fontSize": "10px", "color": color, "marginTop": "2px",
                "fontFamily": FONTS["sans"], "fontVariantNumeric": "tabular-nums",
            }),
        ],
    )


def kpi_strip_layout() -> html.Div:
    """Layout shell — populated by a callback that calls render_kpis()."""
    return html.Div(
        id="bunker-kpis",
        style={
            "display": "grid",
            "gridTemplateColumns": "repeat(4, 1fr)",
            "gap": "1px",
            "background": COLORS["rule"],
            "borderBottom": f"1px solid {COLORS['rule']}",
        },
    )


def render_kpis(k: dict) -> list:
    return [
        kpi_card("Total Volume", _format_number(k["total_volume_mt"], mode="volume"),
                 k["total_volume_delta_pct"], unit="MT"),
        kpi_card("Total Margin", _format_number(k["total_margin"], mode="money"),
                 k["total_margin_delta_pct"]),
        kpi_card("Avg Margin / MT", _format_number(k["avg_margin_per_mt"], mode="per_mt"),
                 k["avg_margin_per_mt_delta_pct"]),
        kpi_card("Transactions", _format_number(k["n_tx"], mode="int"), 0.0),
    ]
