"""KPI card strip built from ``ui.card``/``ui.label`` — pure Python widgets."""
from __future__ import annotations

from nicegui import ui

from bunker_shared.style import COLORS, FONTS


def _delta_glyph(pct: float) -> tuple[str, str]:
    if pct > 0.05:
        return ("▲", COLORS["up"])
    if pct < -0.05:
        return ("▼", COLORS["down"])
    return ("—", COLORS["muted"])


def _format_number(value: float, *, mode: str) -> str:
    if mode == "volume":
        return f"{value:,.0f}"
    if mode == "money":
        return (
            f"${value/1_000_000:,.2f}M"
            if abs(value) >= 1_000_000
            else f"${value:,.0f}"
        )
    if mode == "per_mt":
        return f"${value:,.2f}"
    if mode == "int":
        return f"{int(value):,}"
    return str(value)


def kpi_card(label: str, value: str, delta_pct: float, unit: str = "") -> None:
    """Render one card into the current parent container."""
    arrow, color = _delta_glyph(delta_pct)
    card = ui.card().style(
        f"background:{COLORS['bg']}; padding:14px 16px; border-radius:0; "
        f"box-shadow:none; border-right:1px solid {COLORS['rule']};"
    )
    with card:
        ui.label(label).style(
            f"color:{COLORS['muted']}; font-size:9px; text-transform:uppercase; "
            f"letter-spacing:1.2px; font-family:{FONTS['sans']};"
        )
        with ui.row().style("align-items:baseline; gap:6px; margin-top:2px;"):
            ui.label(value).style(
                f"font-size:22px; font-weight:700; letter-spacing:-0.5px; "
                f"font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;"
            )
            if unit:
                ui.label(unit).style(
                    f"font-size:10px; color:{COLORS['muted']}; font-weight:400;"
                )
        ui.label(f"{arrow} {delta_pct:+.1f}%").style(
            f"font-size:10px; color:{color}; margin-top:2px; "
            f"font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;"
        )


def render_kpis(k: dict) -> None:
    """Emit the 4 KPI cards into the current parent."""
    kpi_card(
        "Total Volume",
        _format_number(k["total_volume_mt"], mode="volume"),
        k["total_volume_delta_pct"],
        unit="MT",
    )
    kpi_card(
        "Total Margin",
        _format_number(k["total_margin"], mode="money"),
        k["total_margin_delta_pct"],
    )
    kpi_card(
        "Avg Margin / MT",
        _format_number(k["avg_margin_per_mt"], mode="per_mt"),
        k["avg_margin_per_mt_delta_pct"],
    )
    kpi_card(
        "Transactions",
        _format_number(k["n_tx"], mode="int"),
        0.0,
    )
