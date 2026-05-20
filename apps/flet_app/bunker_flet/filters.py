"""Filter-rail widgets — date range pickers + multi-select chip groups.

Flet has no native multi-select dropdown, so each categorical filter is a
horizontal row of small toggle-style `Container` chips. State lives on the
`FilterState` dataclass; widgets call `on_change` whenever the user toggles
anything, and the main page wires that into a single re-render.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Callable

import flet as ft

from bunker_shared._constants import (
    END_DATE,
    GRADES,
    PORTS,
    SEGMENTS,
    START_DATE,
)
from bunker_shared.style import COLORS, FONTS


@dataclass
class FilterState:
    """In-memory filter state. The dashboard reads this on every refresh."""

    start_date: date = START_DATE
    end_date: date = END_DATE
    ports: list[str] = field(default_factory=lambda: list(PORTS))
    grades: list[str] = field(default_factory=lambda: list(GRADES))
    segments: list[str] = field(default_factory=lambda: list(SEGMENTS))


def _label(text: str) -> ft.Text:
    return ft.Text(
        text,
        size=9,
        weight=ft.FontWeight.W_600,
        color=COLORS["muted"],
        font_family=FONTS["sans"],
    )


def _chip(label: str, *, active: bool, on_click: Callable[[], None]) -> ft.Container:
    """A single toggle-able pill. Active chips fill with ink-on-bg."""
    return ft.Container(
        content=ft.Text(
            label,
            size=10,
            weight=ft.FontWeight.W_600 if active else ft.FontWeight.W_400,
            color="#ffffff" if active else COLORS["ink"],
            font_family=FONTS["sans"],
        ),
        bgcolor=COLORS["ink"] if active else COLORS["bg"],
        border=ft.Border.all(width=1, color=COLORS["rule"]),
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        margin=ft.Margin.only(right=4, bottom=4),
        on_click=lambda e: on_click(),
    )


def _chip_group(
    label_text: str,
    options: list[str],
    selected: list[str],
    on_change: Callable[[list[str]], None],
) -> ft.Column:
    """A labelled row of toggle chips that mirror a list[str] selection."""

    def _make_row() -> ft.Row:
        chips: list[ft.Container] = []
        for opt in options:
            is_active = opt in selected

            def _toggle(o: str = opt) -> None:
                if o in selected:
                    if len(selected) == 1:
                        # Don't allow zero selections — UX guard.
                        return
                    selected.remove(o)
                else:
                    selected.append(o)
                on_change(selected)

            chips.append(_chip(opt, active=is_active, on_click=_toggle))
        return ft.Row(controls=chips, wrap=True, spacing=0, run_spacing=0)

    return ft.Column(
        controls=[_label(label_text), _make_row()],
        spacing=4,
    )


def build_filter_rail(
    state: FilterState,
    page: ft.Page,
    on_change: Callable[[], None],
) -> ft.Container:
    """Construct the filter rail. Returns the wrapping `Container`.

    Each interaction mutates `state` in place and then calls `on_change()`.
    """
    # ── Date range: two `DatePicker` dialogs triggered by clickable date text
    start_text = ft.Text(
        state.start_date.isoformat(),
        size=11,
        weight=ft.FontWeight.W_600,
        color=COLORS["ink"],
        font_family=FONTS["sans"],
    )
    end_text = ft.Text(
        state.end_date.isoformat(),
        size=11,
        weight=ft.FontWeight.W_600,
        color=COLORS["ink"],
        font_family=FONTS["sans"],
    )

    def _on_start_change(e: ft.Event[ft.DatePicker]) -> None:
        picker = e.control
        if picker.value is None:
            return
        val = picker.value
        if isinstance(val, datetime):
            val = val.date()
        state.start_date = val
        start_text.value = val.isoformat()
        page.update()
        on_change()

    def _on_end_change(e: ft.Event[ft.DatePicker]) -> None:
        picker = e.control
        if picker.value is None:
            return
        val = picker.value
        if isinstance(val, datetime):
            val = val.date()
        state.end_date = val
        end_text.value = val.isoformat()
        page.update()
        on_change()

    start_picker = ft.DatePicker(
        value=state.start_date,
        first_date=START_DATE,
        last_date=END_DATE,
        on_change=_on_start_change,
    )
    end_picker = ft.DatePicker(
        value=state.end_date,
        first_date=START_DATE,
        last_date=END_DATE,
        on_change=_on_end_change,
    )

    def _open_start(_e) -> None:
        page.show_dialog(start_picker)

    def _open_end(_e) -> None:
        page.show_dialog(end_picker)

    date_chip_style = dict(
        bgcolor=COLORS["bg"],
        border=ft.Border.all(width=1, color=COLORS["rule"]),
        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
    )
    start_btn = ft.Container(content=start_text, on_click=_open_start, **date_chip_style)
    end_btn = ft.Container(content=end_text, on_click=_open_end, **date_chip_style)
    date_row = ft.Row(
        controls=[
            start_btn,
            ft.Text("→", size=11, color=COLORS["muted"]),
            end_btn,
        ],
        spacing=6,
    )

    date_col = ft.Column(
        controls=[_label("Date Range"), date_row],
        spacing=4,
    )

    # ── Categorical filters ────────────────────────────────────────────────
    def _ports_changed(_sel: list[str]) -> None:
        on_change()

    def _grades_changed(_sel: list[str]) -> None:
        on_change()

    def _segments_changed(_sel: list[str]) -> None:
        on_change()

    ports_col = _chip_group("Ports", list(PORTS), state.ports, _ports_changed)
    grades_col = _chip_group("Grades", list(GRADES), state.grades, _grades_changed)
    segments_col = _chip_group(
        "Segments", list(SEGMENTS), state.segments, _segments_changed
    )

    return ft.Container(
        content=ft.Row(
            controls=[date_col, ports_col, grades_col, segments_col],
            wrap=True,
            spacing=20,
            run_spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding.symmetric(horizontal=18, vertical=12),
        bgcolor=COLORS["bg"],
        border=ft.Border.only(
            bottom=ft.BorderSide(width=1, color=COLORS["rule"]),
        ),
    )
