"""Panel filter widgets that drive every reactive pane on the dashboard."""
from __future__ import annotations

from dataclasses import dataclass

import panel as pn

from bunker_shared._constants import (
    END_DATE,
    GRADES,
    PORTS,
    SEGMENTS,
    START_DATE,
)
from bunker_shared.style import COLORS, FONTS


_LABEL_STYLES = {
    "color": COLORS["muted"],
    "font-size": "9px",
    "text-transform": "uppercase",
    "letter-spacing": "1.2px",
    "font-family": FONTS["sans"],
    "margin-bottom": "4px",
    "font-weight": "600",
}


@dataclass
class FilterRail:
    """A group of widgets + the Panel row that hosts them."""

    date_range: pn.widgets.DateRangeSlider
    ports: pn.widgets.MultiChoice
    grades: pn.widgets.MultiChoice
    segments: pn.widgets.MultiChoice
    layout: pn.Row


def _labelled(label_text: str, widget: pn.widgets.Widget) -> pn.Column:
    return pn.Column(
        pn.pane.HTML(
            f"<div style='"
            + ";".join(f"{k}:{v}" for k, v in _LABEL_STYLES.items())
            + f"'>{label_text}</div>",
            margin=(0, 0, 0, 0),
        ),
        widget,
        margin=(0, 6, 0, 0),
    )


def build_filter_rail() -> FilterRail:
    """Construct the four filter widgets and return them packaged in a row."""
    date_range = pn.widgets.DateRangeSlider(
        name="",
        start=START_DATE,
        end=END_DATE,
        value=(START_DATE, END_DATE),
        width=260,
    )
    ports = pn.widgets.MultiChoice(
        name="",
        options=PORTS,
        value=list(PORTS),
        width=260,
    )
    grades = pn.widgets.MultiChoice(
        name="",
        options=GRADES,
        value=list(GRADES),
        width=200,
    )
    segments = pn.widgets.MultiChoice(
        name="",
        options=SEGMENTS,
        value=list(SEGMENTS),
        width=220,
    )

    row = pn.Row(
        _labelled("Date Range", date_range),
        _labelled("Ports", ports),
        _labelled("Grades", grades),
        _labelled("Segments", segments),
        styles={
            "background": COLORS["bg"],
            "padding": "12px 18px",
            "border-bottom": f"1px solid {COLORS['rule']}",
            "font-family": FONTS["sans"],
            "flex-wrap": "wrap",
            "gap": "14px",
        },
        sizing_mode="stretch_width",
    )

    return FilterRail(
        date_range=date_range,
        ports=ports,
        grades=grades,
        segments=segments,
        layout=row,
    )
