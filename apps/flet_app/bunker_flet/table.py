"""Transactions table — `ft.DataTable` with manual pagination.

Flet's DataTable doesn't ship with built-in paging, so we slice the
dataframe by page index and rebuild the rows on every change. We cap to a
small page size (25) because each `DataRow` ships across the WebSocket as
a control tree — large pages slow the initial render.
"""
from __future__ import annotations

import math

import flet as ft
import pandas as pd

from bunker_shared.style import COLORS, FONTS

COLUMNS = [
    "date", "port", "grade", "customer_segment",
    "volume_mt", "index_price", "cost", "sell_price",
    "margin_per_mt", "total_margin",
]

TITLES = {
    "date": "Date",
    "port": "Port",
    "grade": "Grade",
    "customer_segment": "Segment",
    "volume_mt": "Volume MT",
    "index_price": "Index $",
    "cost": "Cost $",
    "sell_price": "Sell $",
    "margin_per_mt": "Margin/MT $",
    "total_margin": "Total Margin $",
}

PAGE_SIZE = 25


def _cell_text(value: object, *, color: str = COLORS["ink"]) -> ft.Text:
    return ft.Text(
        str(value),
        size=11,
        color=color,
        font_family=FONTS["sans"],
    )


def _format_value(col: str, val) -> str:
    if pd.isna(val):
        return ""
    if col == "date":
        try:
            return pd.to_datetime(val).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return str(val)
    if col == "volume_mt":
        return f"{float(val):,.0f}"
    if col in {"index_price", "cost", "sell_price", "margin_per_mt"}:
        return f"{float(val):,.2f}"
    if col == "total_margin":
        return f"{float(val):,.0f}"
    return str(val)


class PagedTable:
    """Stateful DataTable with prev/next buttons. `set(df)` resets the cursor."""

    def __init__(self) -> None:
        self._df: pd.DataFrame = pd.DataFrame(columns=COLUMNS)
        self._page = 0

        self._table = ft.DataTable(
            columns=[
                ft.DataColumn(
                    label=ft.Text(
                        TITLES[c],
                        size=9,
                        weight=ft.FontWeight.W_700,
                        color=COLORS["muted"],
                        font_family=FONTS["sans"],
                    ),
                    numeric=c
                    in {
                        "volume_mt",
                        "index_price",
                        "cost",
                        "sell_price",
                        "margin_per_mt",
                        "total_margin",
                    },
                )
                for c in COLUMNS
            ],
            rows=[],
            heading_row_color=COLORS["bg_alt"],
            heading_row_height=32,
            data_row_min_height=28,
            data_row_max_height=36,
            column_spacing=20,
            horizontal_lines=ft.BorderSide(width=1, color=COLORS["rule"]),
            vertical_lines=ft.BorderSide(width=0, color=COLORS["rule"]),
            divider_thickness=0,
        )

        self._page_label = ft.Text(
            "—", size=10, color=COLORS["muted"], font_family=FONTS["sans"]
        )

        self._prev_btn = ft.TextButton(
            content="‹ Prev",
            on_click=self._on_prev,
            style=ft.ButtonStyle(
                color=COLORS["ink"],
                text_style=ft.TextStyle(
                    size=10, font_family=FONTS["sans"], weight=ft.FontWeight.W_600
                ),
            ),
        )
        self._next_btn = ft.TextButton(
            content="Next ›",
            on_click=self._on_next,
            style=ft.ButtonStyle(
                color=COLORS["ink"],
                text_style=ft.TextStyle(
                    size=10, font_family=FONTS["sans"], weight=ft.FontWeight.W_600
                ),
            ),
        )

        self.control = ft.Column(
            controls=[
                ft.Row(
                    controls=[self._table],
                    scroll=ft.ScrollMode.AUTO,
                ),
                ft.Row(
                    controls=[
                        self._prev_btn,
                        self._page_label,
                        self._next_btn,
                    ],
                    alignment=ft.MainAxisAlignment.END,
                    spacing=8,
                ),
            ],
            spacing=4,
        )

    # ── public API ─────────────────────────────────────────────────────────
    def set_data(self, df: pd.DataFrame) -> None:
        cols = [c for c in COLUMNS if c in df.columns]
        self._df = df[cols].copy() if len(df) else pd.DataFrame(columns=COLUMNS)
        self._page = 0
        self._render_page()

    # ── pagination internals ───────────────────────────────────────────────
    def _n_pages(self) -> int:
        if len(self._df) == 0:
            return 1
        return max(1, math.ceil(len(self._df) / PAGE_SIZE))

    def _on_prev(self, _e) -> None:
        if self._page > 0:
            self._page -= 1
            self._render_page()

    def _on_next(self, _e) -> None:
        if self._page < self._n_pages() - 1:
            self._page += 1
            self._render_page()

    def _render_page(self) -> None:
        start = self._page * PAGE_SIZE
        end = start + PAGE_SIZE
        page_df = self._df.iloc[start:end]

        new_rows: list[ft.DataRow] = []
        for _, row in page_df.iterrows():
            cells: list[ft.DataCell] = []
            margin = row.get("margin_per_mt", 0.0)
            try:
                margin_v = float(margin)
            except (TypeError, ValueError):
                margin_v = 0.0
            for c in COLUMNS:
                color = COLORS["ink"]
                if c == "margin_per_mt":
                    color = (
                        COLORS["up"]
                        if margin_v > 0
                        else COLORS["down"]
                        if margin_v < 0
                        else COLORS["ink"]
                    )
                cells.append(
                    ft.DataCell(_cell_text(_format_value(c, row[c]), color=color))
                )
            new_rows.append(ft.DataRow(cells=cells))

        self._table.rows = new_rows
        self._page_label.value = (
            f"{start + 1}–{min(end, len(self._df))} of {len(self._df):,} · "
            f"page {self._page + 1}/{self._n_pages()}"
        )
