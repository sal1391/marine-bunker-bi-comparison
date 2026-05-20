"""KPI strip rendered as styled HTML panes."""
from __future__ import annotations

import panel as pn

from bunker_shared.style import COLORS, FONTS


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


def _delta_glyph(pct: float) -> tuple[str, str]:
    if pct > 0.05:
        return ("▲", COLORS["up"])
    if pct < -0.05:
        return ("▼", COLORS["down"])
    return ("—", COLORS["muted"])


def _kpi_card_html(label: str, value: str, delta_pct: float, unit: str = "") -> str:
    arrow, color = _delta_glyph(delta_pct)
    return f"""
    <div style="background:{COLORS['bg']}; padding:14px 16px; height:100%;">
      <div style="color:{COLORS['muted']}; font-size:9px;
                  text-transform:uppercase; letter-spacing:1.2px;
                  font-family:{FONTS['sans']};">{label}</div>
      <div style="margin-top:2px;">
        <span style="font-size:22px; font-weight:700; letter-spacing:-0.5px;
                     font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;">{value}</span>
        <span style="font-size:10px; color:{COLORS['muted']}; font-weight:400;">
          {(' ' + unit) if unit else ''}
        </span>
      </div>
      <div style="font-size:10px; color:{color}; margin-top:2px;
                  font-family:{FONTS['sans']}; font-variant-numeric:tabular-nums;">
        {arrow} {delta_pct:+.1f}%
      </div>
    </div>
    """


def render_kpis_html(k: dict) -> str:
    """Render the four KPI cards as a single grid of HTML."""
    cards = "".join([
        _kpi_card_html(
            "Total Volume",
            _format_number(k["total_volume_mt"], mode="volume"),
            k["total_volume_delta_pct"],
            unit="MT",
        ),
        _kpi_card_html(
            "Total Margin",
            _format_number(k["total_margin"], mode="money"),
            k["total_margin_delta_pct"],
        ),
        _kpi_card_html(
            "Avg Margin / MT",
            _format_number(k["avg_margin_per_mt"], mode="per_mt"),
            k["avg_margin_per_mt_delta_pct"],
        ),
        _kpi_card_html(
            "Transactions",
            _format_number(k["n_tx"], mode="int"),
            0.0,
        ),
    ])
    return (
        f"<div style='display:grid; grid-template-columns:repeat(4,1fr);"
        f" gap:1px; background:{COLORS['rule']};"
        f" border-bottom:1px solid {COLORS['rule']};'>"
        f"{cards}</div>"
    )


def kpi_pane() -> pn.pane.HTML:
    """Build an empty KPI pane that callers fill via ``.object = ...``."""
    return pn.pane.HTML(
        "",
        sizing_mode="stretch_width",
        margin=0,
    )
