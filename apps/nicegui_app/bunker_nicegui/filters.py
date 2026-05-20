"""Date-range + multi-select filter rail.

All widgets bind directly to ``FilterState``; changes propagate via NiceGUI's
binding loop and the page-level ``@ui.refreshable`` regions re-render.
"""
from __future__ import annotations

from nicegui import ui

from bunker_shared._constants import PORTS, GRADES, SEGMENTS
from bunker_shared.style import COLORS, FONTS

from .state import FilterState


_LABEL_STYLE = (
    f"color:{COLORS['muted']}; font-size:9px; text-transform:uppercase; "
    f"letter-spacing:1.2px; font-family:{FONTS['sans']}; "
    f"margin-bottom:4px; display:block;"
)


def filter_rail(state: FilterState, on_change) -> None:
    """Render the filter rail into the current parent.

    ``on_change`` is invoked after any selection mutates, so the page can
    bump its refresh counter and re-render dependent regions.
    """

    def _bump(_=None):
        # Any selection change clears the heatmap drill-in
        state.clear_drill()
        state.bump()
        on_change()

    with ui.row().style(
        f"display:flex; gap:14px; padding:12px 18px; "
        f"border-bottom:1px solid {COLORS['rule']}; align-items:flex-end; "
        f"flex-wrap:wrap; font-family:{FONTS['sans']}; background:{COLORS['bg']};"
    ):
        with ui.column().style("gap:0;"):
            ui.label("Date Range").style(_LABEL_STYLE)
            with ui.row().style("gap:6px;"):
                ui.input(value=state.start_date) \
                    .props('type=date dense outlined') \
                    .style("min-width:140px;") \
                    .bind_value(state, 'start_date') \
                    .on('change', _bump)
                ui.input(value=state.end_date) \
                    .props('type=date dense outlined') \
                    .style("min-width:140px;") \
                    .bind_value(state, 'end_date') \
                    .on('change', _bump)

        with ui.column().style("gap:0;"):
            ui.label("Ports").style(_LABEL_STYLE)
            ui.select(
                options=list(PORTS),
                value=list(state.ports),
                multiple=True,
                on_change=_bump,
            ).props('dense outlined use-chips') \
                .style("min-width:240px; font-size:12px;") \
                .bind_value(state, 'ports')

        with ui.column().style("gap:0;"):
            ui.label("Grades").style(_LABEL_STYLE)
            ui.select(
                options=list(GRADES),
                value=list(state.grades),
                multiple=True,
                on_change=_bump,
            ).props('dense outlined use-chips') \
                .style("min-width:180px; font-size:12px;") \
                .bind_value(state, 'grades')

        with ui.column().style("gap:0;"):
            ui.label("Segments").style(_LABEL_STYLE)
            ui.select(
                options=list(SEGMENTS),
                value=list(state.segments),
                multiple=True,
                on_change=_bump,
            ).props('dense outlined use-chips') \
                .style("min-width:200px; font-size:12px;") \
                .bind_value(state, 'segments')
