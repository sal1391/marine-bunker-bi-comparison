"""Top-level Flet page assembly.

Layout (top → bottom):
  1. Header band — black background, "Bunker" wordmark in Georgia bold,
     live clock on the right (ticked from a daemon thread)
  2. Sub-nav — row of TextButtons
  3. Filter rail — date pickers + multi-select chip groups
  4. KPI strip — four AnimatedSwitcher-wrapped cards
  5. Time-series LineChart (one series per port)
  6. Two-column row: grade × segment BarChart + custom heatmap grid
  7. Export bar — IconButton triggers FilePicker.save_file
  8. Transactions table — DataTable with manual pagination
"""
from __future__ import annotations

import io
import threading
import time
from datetime import datetime

import flet as ft

from bunker_shared.data import filter_data, get_data, kpis
from bunker_shared.style import COLORS, FONTS

from .charts import (
    build_grade_segment_chart,
    build_grade_segment_legend,
    build_heatmap,
    build_timeseries_chart,
)
from .filters import FilterState, build_filter_rail
from .kpis import build_kpi_strip, update_kpi_strip
from .table import PagedTable
from .tray import install_tray_icon


def _filtered(state: FilterState):
    df = get_data()
    return filter_data(
        df,
        date_range=(state.start_date, state.end_date),
        ports=state.ports,
        grades=state.grades,
        segments=state.segments,
    )


def _header_band(clock_text: ft.Text) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(
                            "Bunker",
                            size=18,
                            weight=ft.FontWeight.W_900,
                            color="#ffffff",
                            font_family=FONTS["serif"],
                        ),
                        ft.Text(
                            "Margin Monitor — Flet",
                            size=11,
                            color="#bbbbbb",
                            font_family=FONTS["sans"],
                        ),
                    ],
                    spacing=14,
                    vertical_alignment=ft.CrossAxisAlignment.BASELINE,
                ),
                clock_text,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=COLORS["header_bg"],
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        border=ft.Border.only(
            bottom=ft.BorderSide(width=3, color=COLORS["accent"]),
        ),
    )


def _subnav() -> ft.Container:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]
    children: list[ft.Control] = []
    for i, tab in enumerate(tabs):
        active = i == 0
        children.append(
            ft.Container(
                content=ft.Text(
                    tab,
                    size=10,
                    weight=ft.FontWeight.W_700 if active else ft.FontWeight.W_400,
                    color=COLORS["ink"] if active else COLORS["muted"],
                    font_family=FONTS["sans"],
                ),
                padding=ft.Padding.only(bottom=4),
                border=ft.Border.only(
                    bottom=ft.BorderSide(
                        width=2 if active else 0,
                        color=COLORS["accent"] if active else "transparent",
                    ),
                ),
            )
        )
    return ft.Container(
        content=ft.Row(controls=children, spacing=18),
        bgcolor=COLORS["bg_alt"],
        padding=ft.Padding.symmetric(horizontal=18, vertical=6),
        border=ft.Border.only(
            bottom=ft.BorderSide(width=1, color=COLORS["rule"]),
        ),
    )


def _section_title(text: str) -> ft.Text:
    return ft.Text(
        text,
        size=13,
        weight=ft.FontWeight.W_700,
        color=COLORS["ink"],
        font_family=FONTS["serif"],
    )


def _clock_ticker(page: ft.Page, clock_text: ft.Text) -> None:
    """Update the header clock once per second. Bails on page close."""
    while True:
        clock_text.value = (
            f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}"
        )
        try:
            page.update()
        except Exception:  # noqa: BLE001 - page closed / disconnected
            return
        time.sleep(1)


def main(page: ft.Page) -> None:
    """Flet entry point. Called for every connected client."""
    page.title = "Bunker — Flet"
    page.bgcolor = COLORS["bg"]
    page.padding = 0
    page.scroll = ft.ScrollMode.AUTO

    # ── State ─────────────────────────────────────────────────────────────
    state = FilterState()

    # Live header clock
    clock_text = ft.Text(
        f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}",
        size=10,
        color="#999999",
        font_family=FONTS["sans"],
    )

    # ── Build chrome ──────────────────────────────────────────────────────
    header = _header_band(clock_text)
    subnav = _subnav()

    # ── KPI strip ─────────────────────────────────────────────────────────
    kpi_strip, kpi_cards = build_kpi_strip()

    # ── Chart containers (we swap their `content` on filter change) ───────
    ts_chart_wrap = ft.Container(
        content=build_timeseries_chart(_filtered(state)),
        bgcolor=COLORS["bg"],
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
    )

    bar_chart_wrap = ft.Container(
        content=ft.Column(
            controls=[
                build_grade_segment_legend(),
                build_grade_segment_chart(_filtered(state)),
            ],
            spacing=8,
        ),
        bgcolor=COLORS["bg"],
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        expand=True,
    )

    heatmap_wrap = ft.Container(
        content=build_heatmap(_filtered(state)),
        bgcolor=COLORS["bg"],
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        expand=True,
    )

    # ── Transactions table ────────────────────────────────────────────────
    paged_table = PagedTable()
    paged_table.set_data(_filtered(state).head(1000))

    # ── CSV export — FilePicker.save_file in overlay ──────────────────────
    file_picker = ft.FilePicker()
    page.overlay.append(file_picker)

    def _on_export(_e) -> None:
        df = _filtered(state)
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        target = file_picker.save_file(
            dialog_title="Save bunker_filtered.csv",
            file_name="bunker_filtered.csv",
            allowed_extensions=["csv"],
            src_bytes=buf.getvalue().encode("utf-8"),
        )
        # `save_file` returns immediately in async pickers; older sync
        # builds returned the chosen path. Either way we've shipped bytes.
        _ = target

    export_button = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(icon=ft.Icons.DOWNLOAD, color="#ffffff", size=14),
                ft.Text(
                    "Export CSV",
                    size=10,
                    weight=ft.FontWeight.W_700,
                    color="#ffffff",
                    font_family=FONTS["sans"],
                ),
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=COLORS["ink"],
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        on_click=_on_export,
    )

    # ── Refresh handler ───────────────────────────────────────────────────
    def _refresh() -> None:
        df = _filtered(state)
        update_kpi_strip(kpi_cards, kpis(df))
        ts_chart_wrap.content = build_timeseries_chart(df)
        bar_chart_wrap.content = ft.Column(
            controls=[
                build_grade_segment_legend(),
                build_grade_segment_chart(df),
            ],
            spacing=8,
        )
        heatmap_wrap.content = build_heatmap(df)
        paged_table.set_data(df.head(1000))
        page.update()

    # Initial KPI render
    update_kpi_strip(kpi_cards, kpis(_filtered(state)))

    # ── Filter rail ───────────────────────────────────────────────────────
    filter_rail = build_filter_rail(state, page, on_change=_refresh)

    # ── Assembly ──────────────────────────────────────────────────────────
    page.add(
        header,
        subnav,
        filter_rail,
        kpi_strip,
        ts_chart_wrap,
        ft.Container(
            content=ft.Row(
                controls=[bar_chart_wrap, heatmap_wrap],
                spacing=1,
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            bgcolor=COLORS["rule"],
        ),
        ft.Container(
            content=ft.Row(
                controls=[export_button],
                alignment=ft.MainAxisAlignment.END,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=8),
            bgcolor=COLORS["bg"],
        ),
        ft.Container(
            content=ft.Column(
                controls=[_section_title("Transactions"), paged_table.control],
                spacing=8,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            bgcolor=COLORS["bg"],
            border=ft.Border.only(
                top=ft.BorderSide(width=1, color=COLORS["rule"]),
            ),
        ),
    )

    # ── Showcase 3: tray icon (best-effort) ───────────────────────────────
    install_tray_icon(page)

    # ── Live clock thread ─────────────────────────────────────────────────
    threading.Thread(
        target=_clock_ticker, args=(page, clock_text), daemon=True
    ).start()
