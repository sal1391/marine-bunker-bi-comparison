"""KPI strip — four cards with `AnimatedSwitcher`-wrapped values.

This is showcase #2: whenever filters change and a KPI's numeric value
updates, the new value fades in via Flutter's native animation primitives
instead of replacing instantly. The transition is wrapped in a `Container`
that owns the card chrome.
"""
from __future__ import annotations

import flet as ft

from bunker_shared.style import COLORS, FONTS


def _format(value: float, mode: str) -> str:
    if mode == "volume":
        return f"{value:,.0f}"
    if mode == "money":
        if abs(value) >= 1_000_000:
            return f"${value / 1_000_000:,.2f}M"
        return f"${value:,.0f}"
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


class KpiCard:
    """One KPI card. ``set(value, delta_pct)`` swaps the inner Text inside an
    `AnimatedSwitcher`, triggering the FADE transition.
    """

    def __init__(self, label: str, *, unit: str = "") -> None:
        self.label = label
        self.unit = unit
        self._counter = 0

        # The value+delta rendered as a Column inside the switcher.
        self._switcher = ft.AnimatedSwitcher(
            content=self._build_inner("—", 0.0, key="init"),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=350,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
        )

        self.control = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        label,
                        size=9,
                        weight=ft.FontWeight.W_600,
                        color=COLORS["muted"],
                        font_family=FONTS["sans"],
                    ),
                    self._switcher,
                ],
                spacing=2,
            ),
            bgcolor=COLORS["bg"],
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            expand=True,
            height=92,
        )

    def _build_inner(
        self, value_str: str, delta_pct: float, *, key: str
    ) -> ft.Control:
        arrow, color = _delta_glyph(delta_pct)
        return ft.Column(
            key=key,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(
                            value_str,
                            size=22,
                            weight=ft.FontWeight.BOLD,
                            color=COLORS["ink"],
                            font_family=FONTS["sans"],
                        ),
                        ft.Text(
                            self.unit,
                            size=10,
                            color=COLORS["muted"],
                            font_family=FONTS["sans"],
                        ) if self.unit else ft.Container(width=0),
                    ],
                    spacing=4,
                    vertical_alignment=ft.CrossAxisAlignment.BASELINE,
                ),
                ft.Text(
                    f"{arrow} {delta_pct:+.1f}%",
                    size=10,
                    color=color,
                    font_family=FONTS["sans"],
                ),
            ],
            spacing=2,
        )

    def set(self, value: float, delta_pct: float, *, mode: str) -> None:
        self._counter += 1
        value_str = _format(value, mode)
        self._switcher.content = self._build_inner(
            value_str, delta_pct, key=f"k{self._counter}"
        )


def build_kpi_strip() -> tuple[ft.Container, dict[str, KpiCard]]:
    """Return the strip container + the four named cards for easy update."""
    volume = KpiCard("Total Volume", unit="MT")
    margin = KpiCard("Total Margin")
    avg = KpiCard("Avg Margin / MT")
    n_tx = KpiCard("Transactions")

    strip = ft.Container(
        content=ft.Row(
            controls=[volume.control, margin.control, avg.control, n_tx.control],
            spacing=1,
            expand=False,
        ),
        bgcolor=COLORS["rule"],
        border=ft.Border.only(
            bottom=ft.BorderSide(width=1, color=COLORS["rule"]),
        ),
    )

    return strip, {"volume": volume, "margin": margin, "avg": avg, "n_tx": n_tx}


def update_kpi_strip(cards: dict[str, KpiCard], k: dict) -> None:
    cards["volume"].set(
        k["total_volume_mt"], k["total_volume_delta_pct"], mode="volume"
    )
    cards["margin"].set(
        k["total_margin"], k["total_margin_delta_pct"], mode="money"
    )
    cards["avg"].set(
        k["avg_margin_per_mt"], k["avg_margin_per_mt_delta_pct"], mode="per_mt"
    )
    cards["n_tx"].set(float(k["n_tx"]), 0.0, mode="int")
