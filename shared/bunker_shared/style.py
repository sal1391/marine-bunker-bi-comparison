"""Bloomberg.com Markets visual constants shared by every app.

These values are the single source of truth for the design language.
"""
from __future__ import annotations


COLORS: dict[str, str] = {
    "bg":        "#ffffff",
    "bg_alt":    "#f4f4f2",
    "ink":       "#0a0a0a",
    "muted":     "#666666",
    "rule":      "#e4e4e0",
    "accent":    "#fa5300",   # Bloomberg orange
    "up":        "#0a8754",
    "down":      "#c5283d",
    "header_bg": "#000000",
}

FONTS: dict[str, str] = {
    "serif": 'Georgia, "Times New Roman", serif',
    "sans":  'Inter, "Helvetica Neue", Arial, sans-serif',
    "tnum":  "tabular-nums",
}

PORT_PALETTE: dict[str, str] = {
    "Singapore": "#fa5300",
    "Rotterdam": "#1b4dd9",
    "Fujairah":  "#0a8754",
    "Houston":   "#7c3aed",
    "Panama":    "#c5283d",
    "Gibraltar": "#0891b2",
    "Algeciras": "#d97706",
    "Hong Kong": "#374151",
}

# ─────────────────────────────────────────────────────────────────────────────
# Plotly template
# ─────────────────────────────────────────────────────────────────────────────
PLOTLY_TEMPLATE_NAME: str = "bunker"

PLOTLY_TEMPLATE: dict = {
    "layout": {
        "paper_bgcolor": COLORS["bg"],
        "plot_bgcolor": COLORS["bg"],
        "font": {
            "family": FONTS["sans"],
            "color": COLORS["ink"],
            "size": 12,
        },
        "title": {
            "font": {"family": FONTS["serif"], "size": 14, "color": COLORS["ink"]},
            "x": 0.0,
            "xanchor": "left",
        },
        "colorway": list(PORT_PALETTE.values()),
        "xaxis": {
            "showgrid": False,
            "showline": True,
            "linecolor": COLORS["rule"],
            "ticks": "outside",
            "tickcolor": COLORS["rule"],
            "tickfont": {"family": FONTS["sans"], "size": 10, "color": COLORS["muted"]},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": COLORS["rule"],
            "gridwidth": 1,
            "zeroline": False,
            "showline": False,
            "tickfont": {"family": FONTS["sans"], "size": 10, "color": COLORS["muted"]},
        },
        "legend": {
            "bgcolor": COLORS["bg"],
            "bordercolor": COLORS["rule"],
            "borderwidth": 1,
            "font": {"family": FONTS["sans"], "size": 10, "color": COLORS["ink"]},
            "orientation": "h",
            "y": -0.18,
        },
        "hoverlabel": {
            "bgcolor": COLORS["bg"],
            "bordercolor": COLORS["accent"],
            "font": {"family": FONTS["sans"], "size": 11, "color": COLORS["ink"]},
        },
        "margin": {"l": 48, "r": 16, "t": 32, "b": 40},
    }
}


def register_template() -> None:
    """Register the template with plotly.io so it can be referenced by name."""
    import plotly.graph_objects as go
    import plotly.io as pio
    pio.templates[PLOTLY_TEMPLATE_NAME] = go.layout.Template(PLOTLY_TEMPLATE)
