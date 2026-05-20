"""Reflex Bunker Margin Monitor — top-level page assembly.

Three routes:
    /                — full dashboard
    /port/[port]     — dashboard pre-filtered to a single port (drill-in)
    /grade/[grade]   — dashboard pre-filtered to a single grade (drill-in)

The shared FastAPI sidecar at ``/parity/export`` is mounted via
``api_transformer`` so the parity test can hit the backend port (8505)
directly. The user-facing dashboard runs on the frontend port (8005).
"""
from __future__ import annotations

import reflex as rx

from bunker_shared._constants import PORTS, GRADES, SEGMENTS
from bunker_shared.style import COLORS, FONTS, PORT_PALETTE

from .parity import build_fastapi
from .state import State


# ── Style helpers (inline so we don't depend on Tailwind/Radix tokens) ──────
HEADER_STYLE = {
    "background": COLORS["header_bg"],
    "color": "#ffffff",
    "padding": "10px 18px",
    "display": "flex",
    "justify_content": "space-between",
    "align_items": "center",
    "border_bottom": f"3px solid {COLORS['accent']}",
    "width": "100%",
    "box_sizing": "border-box",
}

SUBNAV_STYLE = {
    "background": COLORS["bg_alt"],
    "border_bottom": f"1px solid {COLORS['rule']}",
    "padding": "6px 18px",
    "display": "flex",
    "gap": "18px",
    "font_size": "10px",
    "letter_spacing": "1px",
    "text_transform": "uppercase",
    "color": COLORS["muted"],
    "width": "100%",
    "box_sizing": "border-box",
}

FILTER_ROW_STYLE = {
    "display": "flex",
    "gap": "14px",
    "padding": "12px 18px",
    "border_bottom": f"1px solid {COLORS['rule']}",
    "align_items": "flex-end",
    "flex_wrap": "wrap",
    "background": COLORS["bg"],
    "width": "100%",
    "box_sizing": "border-box",
}

LABEL_STYLE = {
    "color": COLORS["muted"],
    "font_size": "9px",
    "text_transform": "uppercase",
    "letter_spacing": "1.2px",
    "font_family": FONTS["sans"],
    "margin_bottom": "4px",
    "display": "block",
}

CARD_STYLE = {
    "background": COLORS["bg"],
    "padding": "14px 16px",
    "border_right": f"1px solid {COLORS['rule']}",
    "border_radius": "0",
}

SECTION_TITLE_STYLE = {
    "font_family": FONTS["serif"],
    "font_weight": "700",
    "font_size": "13px",
    "border_bottom": f"1px solid {COLORS['rule']}",
    "padding_bottom": "6px",
    "margin_bottom": "10px",
}

PANEL_STYLE = {
    "background": COLORS["bg"],
    "padding": "14px 16px",
    "width": "100%",
    "box_sizing": "border-box",
}

# Colours used by the recharts bar/line series — derived from the shared
# palette so all 6 apps render the same Bloomberg-orange/ink/muted family.
BAR_COLORS = [COLORS["accent"], COLORS["ink"], COLORS["muted"]]


def _header() -> rx.Component:
    return rx.box(
        rx.box(
            rx.text(
                "Bunker",
                style={
                    "font_family": FONTS["serif"],
                    "font_weight": "900",
                    "font_size": "18px",
                    "letter_spacing": "-0.5px",
                    "color": "#fff",
                },
            ),
            rx.text(
                "Margin Monitor",
                style={
                    "color": "#bbb",
                    "font_size": "11px",
                    "letter_spacing": "1px",
                    "text_transform": "uppercase",
                    "margin_left": "14px",
                },
            ),
            style={"display": "flex", "align_items": "baseline"},
        ),
        rx.moment(
            interval=1000,
            format="[LIVE · ]DD MMM YYYY · HH:mm:ss",
            style={
                "color": "#999",
                "font_size": "10px",
                "letter_spacing": "0.5px",
                "font_family": FONTS["sans"],
                "font_variant_numeric": "tabular-nums",
            },
        ),
        style=HEADER_STYLE,
    )


def _subnav(active: str = "Overview") -> rx.Component:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]

    def _tab(t: str) -> rx.Component:
        active_style = {
            "color": COLORS["ink"],
            "font_weight": "700",
            "border_bottom": f"2px solid {COLORS['accent']}",
            "padding_bottom": "4px",
        }
        idle_style = {"color": COLORS["muted"], "padding_bottom": "4px"}
        return rx.text(t, style=active_style if t == active else idle_style)

    return rx.box(
        *[_tab(t) for t in tabs],
        style=SUBNAV_STYLE,
    )


def _multi_select(label: str, options: list[str], values_var,
                  toggle_handler) -> rx.Component:
    """Render a labelled chip-style multi-select.

    Reflex's stock ``rx.select`` is single-select; the toggle-chip pattern
    keeps the multi-select fully reactive without pulling in a custom
    component.
    """
    def _chip(opt: str) -> rx.Component:
        # `values_var.contains(opt)` compiles to a reactive predicate
        is_on = values_var.contains(opt)
        return rx.button(
            opt,
            on_click=toggle_handler(opt),
            style={
                "background": rx.cond(is_on, COLORS["ink"], COLORS["bg"]),
                "color": rx.cond(is_on, "#ffffff", COLORS["ink"]),
                "border": f"1px solid {COLORS['rule']}",
                "padding": "4px 8px",
                "font_size": "10px",
                "letter_spacing": "0.5px",
                "font_family": FONTS["sans"],
                "border_radius": "2px",
                "cursor": "pointer",
                "min_height": "0",
            },
        )

    return rx.box(
        rx.text(label, style=LABEL_STYLE),
        rx.box(
            *[_chip(o) for o in options],
            style={"display": "flex", "gap": "4px", "flex_wrap": "wrap"},
        ),
    )


def _filter_rail() -> rx.Component:
    return rx.box(
        rx.box(
            rx.text("Date Range", style=LABEL_STYLE),
            rx.box(
                rx.input(
                    type="date",
                    value=State.start_date,
                    on_change=State.set_start_date,
                    style={
                        "border": f"1px solid {COLORS['rule']}",
                        "padding": "4px 6px",
                        "font_size": "12px",
                        "font_family": FONTS["sans"],
                        "min_width": "140px",
                    },
                ),
                rx.input(
                    type="date",
                    value=State.end_date,
                    on_change=State.set_end_date,
                    style={
                        "border": f"1px solid {COLORS['rule']}",
                        "padding": "4px 6px",
                        "font_size": "12px",
                        "font_family": FONTS["sans"],
                        "min_width": "140px",
                    },
                ),
                style={"display": "flex", "gap": "6px"},
            ),
        ),
        _multi_select("Ports", list(PORTS), State.selected_ports, State.toggle_port),
        _multi_select("Grades", list(GRADES), State.selected_grades, State.toggle_grade),
        _multi_select("Segments", list(SEGMENTS), State.selected_segments, State.toggle_segment),
        # CSV upload showcase
        rx.box(
            rx.text("Upload CSV", style=LABEL_STYLE),
            rx.upload(
                rx.button(
                    "Choose file",
                    style={
                        "background": COLORS["bg"],
                        "color": COLORS["ink"],
                        "border": f"1px solid {COLORS['rule']}",
                        "padding": "4px 10px",
                        "font_size": "10px",
                        "text_transform": "uppercase",
                        "letter_spacing": "1px",
                        "cursor": "pointer",
                        "border_radius": "0",
                    },
                ),
                id="bunker_upload",
                accept={"text/csv": [".csv"]},
                max_files=1,
                on_drop=State.handle_upload(rx.upload_files(upload_id="bunker_upload")),
                border=f"1px dashed {COLORS['rule']}",
                padding="6px 10px",
            ),
            rx.cond(
                State.upload_count > 0,
                rx.box(
                    rx.text(
                        State.upload_message,
                        style={"font_size": "9px", "color": COLORS["muted"]},
                    ),
                    rx.button(
                        "Clear",
                        on_click=State.clear_upload,
                        style={
                            "background": "transparent",
                            "color": COLORS["accent"],
                            "border": "none",
                            "font_size": "9px",
                            "text_transform": "uppercase",
                            "letter_spacing": "1px",
                            "cursor": "pointer",
                            "padding": "0",
                            "min_height": "0",
                            "margin_top": "2px",
                        },
                    ),
                ),
                rx.fragment(),
            ),
        ),
        style=FILTER_ROW_STYLE,
    )


def _kpi_card(label: str, value, delta, direction) -> rx.Component:
    return rx.box(
        rx.text(
            label,
            style={
                "color": COLORS["muted"],
                "font_size": "9px",
                "text_transform": "uppercase",
                "letter_spacing": "1.2px",
                "font_family": FONTS["sans"],
            },
        ),
        rx.text(
            value,
            style={
                "font_size": "22px",
                "font_weight": "700",
                "letter_spacing": "-0.5px",
                "font_family": FONTS["sans"],
                "font_variant_numeric": "tabular-nums",
                "margin_top": "2px",
            },
        ),
        rx.text(
            delta,
            style={
                "font_size": "10px",
                "font_family": FONTS["sans"],
                "font_variant_numeric": "tabular-nums",
                "margin_top": "2px",
                "color": rx.match(
                    direction,
                    ("UP", COLORS["up"]),
                    ("DOWN", COLORS["down"]),
                    COLORS["muted"],
                ),
            },
        ),
        style=CARD_STYLE,
    )


def _kpi_strip() -> rx.Component:
    return rx.box(
        _kpi_card("Total Volume MT", State.kpi_volume,
                  State.kpi_volume_delta, State.kpi_volume_dir),
        _kpi_card("Total Margin", State.kpi_margin,
                  State.kpi_margin_delta, State.kpi_margin_dir),
        _kpi_card("Avg Margin / MT", State.kpi_avg,
                  State.kpi_avg_delta, State.kpi_avg_dir),
        _kpi_card("Transactions", State.kpi_count, "—", "FLAT"),
        style={
            "display": "grid",
            "grid_template_columns": "repeat(4, 1fr)",
            "gap": "1px",
            "background": COLORS["rule"],
            "border_bottom": f"1px solid {COLORS['rule']}",
            "width": "100%",
        },
    )


def _drill_bar() -> rx.Component:
    return rx.cond(
        State.has_drill,
        rx.box(
            rx.text("Drill-in:",
                    style={"color": COLORS["muted"], "font_size": "10px",
                           "text_transform": "uppercase",
                           "letter_spacing": "1px"}),
            rx.text(State.drill_label,
                    style={"color": COLORS["ink"], "font_weight": "700",
                           "font_size": "10px",
                           "text_transform": "uppercase",
                           "letter_spacing": "1px"}),
            rx.button(
                "Clear",
                on_click=State.clear_drill,
                style={
                    "background": "transparent",
                    "border": "none",
                    "color": COLORS["accent"],
                    "font_size": "10px",
                    "letter_spacing": "1px",
                    "text_transform": "uppercase",
                    "cursor": "pointer",
                    "padding": "0",
                    "min_height": "0",
                },
            ),
            style={
                "padding": "6px 18px",
                "background": COLORS["bg_alt"],
                "border_bottom": f"1px solid {COLORS['rule']}",
                "display": "flex",
                "gap": "10px",
                "align_items": "center",
                "font_family": FONTS["sans"],
            },
        ),
        rx.fragment(),
    )


def _line_chart() -> rx.Component:
    """Multi-port daily-margin line chart via rx.recharts."""
    lines = [
        rx.recharts.line(
            data_key=p,
            stroke=PORT_PALETTE[p],
            dot=False,
            stroke_width=1.4,
            type_="monotone",
        )
        for p in PORTS
    ]
    return rx.box(
        rx.text("Daily Margin by Port", style=SECTION_TITLE_STYLE),
        rx.recharts.line_chart(
            rx.recharts.cartesian_grid(stroke=COLORS["rule"], stroke_dasharray="0"),
            rx.recharts.x_axis(data_key="date",
                               tick={"fontSize": 10, "fill": COLORS["muted"]}),
            rx.recharts.y_axis(tick={"fontSize": 10, "fill": COLORS["muted"]}),
            rx.recharts.legend(),
            rx.recharts.graphing_tooltip(),
            *lines,
            data=State.timeseries_data,
            width="100%",
            height=320,
        ),
        style=PANEL_STYLE,
    )


def _bar_chart() -> rx.Component:
    bars = [
        rx.recharts.bar(
            data_key=seg,
            fill=BAR_COLORS[i % len(BAR_COLORS)],
            stroke=BAR_COLORS[i % len(BAR_COLORS)],
        )
        for i, seg in enumerate(SEGMENTS)
    ]
    return rx.box(
        rx.text("Margin by Grade × Segment", style=SECTION_TITLE_STYLE),
        rx.recharts.bar_chart(
            rx.recharts.cartesian_grid(stroke=COLORS["rule"], stroke_dasharray="0"),
            rx.recharts.x_axis(data_key="grade",
                               tick={"fontSize": 10, "fill": COLORS["muted"]}),
            rx.recharts.y_axis(tick={"fontSize": 10, "fill": COLORS["muted"]}),
            rx.recharts.legend(),
            rx.recharts.graphing_tooltip(),
            *bars,
            data=State.grade_segment_data,
            width="100%",
            height=300,
        ),
        style=PANEL_STYLE,
    )


def _heatmap() -> rx.Component:
    """Custom port × grade heatmap.

    Reflex's recharts integration doesn't ship a heat-map primitive, so we
    render a CSS grid of coloured boxes — pure Python, no extra component
    imports. Same data semantics as the other apps.
    """

    def _cell(cell) -> rx.Component:
        return rx.box(
            rx.text(
                cell["value_label"],
                style={
                    "font_size": "10px",
                    "font_variant_numeric": "tabular-nums",
                    "font_family": FONTS["sans"],
                    "color": COLORS["ink"],
                    "text_align": "center",
                },
            ),
            style={
                "background": cell["color"],
                "padding": "10px 6px",
                "border": f"1px solid {COLORS['rule']}",
                "min_height": "36px",
                "display": "flex",
                "align_items": "center",
                "justify_content": "center",
            },
        )

    # Build a fixed grid of len(PORTS) rows × (1 label + len(GRADES)) cols.
    grade_header = [
        rx.text(
            "",
            style={"background": COLORS["bg_alt"], "padding": "6px"},
        )
    ] + [
        rx.text(
            g,
            style={
                "background": COLORS["bg_alt"],
                "padding": "6px",
                "font_size": "10px",
                "text_transform": "uppercase",
                "letter_spacing": "1px",
                "color": COLORS["muted"],
                "text_align": "center",
                "font_family": FONTS["sans"],
            },
        )
        for g in GRADES
    ]

    # We can't iterate Python-side over State.heatmap_cells (it's a Var), so
    # use rx.foreach. The cells are emitted in row-major (port, grade) order,
    # which lines up with our CSS grid declaration.
    return rx.box(
        rx.text("Avg Margin / MT — Port × Grade", style=SECTION_TITLE_STYLE),
        rx.box(
            # Header row
            *grade_header,
            # Body — one label cell + len(GRADES) heatmap cells per port row.
            # To stay in pure rx.foreach territory we render cells linearly
            # and use CSS Grid auto-flow to lay them out. Each port row is
            # preceded by its label.
            *[
                rx.fragment(
                    rx.text(
                        p,
                        style={
                            "background": COLORS["bg_alt"],
                            "padding": "6px",
                            "font_size": "10px",
                            "letter_spacing": "0.5px",
                            "color": COLORS["ink"],
                            "font_family": FONTS["sans"],
                            "display": "flex",
                            "align_items": "center",
                        },
                    ),
                    *[
                        # Cell at (row=i, col=j) in our row-major heatmap_cells list
                        # = index i * len(GRADES) + j
                        rx.box(
                            rx.text(
                                State.heatmap_cells[i * len(GRADES) + j][
                                    "value_label"
                                ],
                                style={
                                    "font_size": "10px",
                                    "font_variant_numeric": "tabular-nums",
                                    "font_family": FONTS["sans"],
                                    "color": COLORS["ink"],
                                    "text_align": "center",
                                },
                            ),
                            style={
                                "background": State.heatmap_cells[
                                    i * len(GRADES) + j
                                ]["color"],
                                "padding": "10px 6px",
                                "border": f"1px solid {COLORS['rule']}",
                                "min_height": "36px",
                                "display": "flex",
                                "align_items": "center",
                                "justify_content": "center",
                            },
                        )
                        for j in range(len(GRADES))
                    ],
                )
                for i, p in enumerate(PORTS)
            ],
            style={
                "display": "grid",
                "grid_template_columns": f"120px repeat({len(GRADES)}, 1fr)",
                "gap": "1px",
                "background": COLORS["rule"],
                "width": "100%",
            },
        ),
        style=PANEL_STYLE,
    )


def _table() -> rx.Component:
    head = rx.table.row(
        rx.table.column_header_cell("Date"),
        rx.table.column_header_cell("Port"),
        rx.table.column_header_cell("Grade"),
        rx.table.column_header_cell("Segment"),
        rx.table.column_header_cell("Vol MT", style={"text_align": "right"}),
        rx.table.column_header_cell("Index $", style={"text_align": "right"}),
        rx.table.column_header_cell("Cost $", style={"text_align": "right"}),
        rx.table.column_header_cell("Sell $", style={"text_align": "right"}),
        rx.table.column_header_cell("Margin / MT", style={"text_align": "right"}),
        rx.table.column_header_cell("Total Margin", style={"text_align": "right"}),
    )

    def _row(row) -> rx.Component:
        return rx.table.row(
            rx.table.cell(row["date"]),
            rx.table.cell(row["port"]),
            rx.table.cell(row["grade"]),
            rx.table.cell(row["customer_segment"]),
            rx.table.cell(row["volume_mt_fmt"], style={"text_align": "right"}),
            rx.table.cell(row["index_price_fmt"], style={"text_align": "right"}),
            rx.table.cell(row["cost_fmt"], style={"text_align": "right"}),
            rx.table.cell(row["sell_price_fmt"], style={"text_align": "right"}),
            rx.table.cell(
                row["margin_per_mt_fmt"],
                style={
                    "text_align": "right",
                    "color": rx.cond(row["margin_pos"], COLORS["up"], COLORS["down"]),
                    "font_variant_numeric": "tabular-nums",
                },
            ),
            rx.table.cell(
                row["total_margin_fmt"],
                style={"text_align": "right", "font_variant_numeric": "tabular-nums"},
            ),
        )

    return rx.box(
        rx.text(
            "Transactions (first 200 rows)",
            style=SECTION_TITLE_STYLE,
        ),
        rx.table.root(
            rx.table.header(head),
            rx.table.body(rx.foreach(State.table_rows, _row)),
            style={"width": "100%", "font_size": "11px"},
        ),
        style={
            **PANEL_STYLE,
            "border_top": f"1px solid {COLORS['rule']}",
        },
    )


def _export_bar() -> rx.Component:
    return rx.box(
        rx.button(
            "Export CSV",
            on_click=State.trigger_export,
            style={
                "background": COLORS["ink"],
                "color": "#fff",
                "border": "none",
                "padding": "6px 14px",
                "font_family": FONTS["sans"],
                "font_size": "10px",
                "letter_spacing": "1px",
                "text_transform": "uppercase",
                "cursor": "pointer",
                "border_radius": "0",
            },
        ),
        style={
            "display": "flex",
            "justify_content": "flex_end",
            "padding": "8px 16px",
            "background": COLORS["bg"],
            "width": "100%",
            "box_sizing": "border-box",
        },
    )


def _dashboard() -> rx.Component:
    """Full page body — used by every route. Pre-filtering for ``/port/[port]``
    and ``/grade/[grade]`` happens in ``on_load`` handlers attached at
    ``add_page`` time."""
    return rx.box(
        _header(),
        _subnav("Overview"),
        _filter_rail(),
        _kpi_strip(),
        _drill_bar(),
        # Row 1: line chart spans full width
        _line_chart(),
        # Row 2: bar chart + heatmap side-by-side
        rx.box(
            _bar_chart(),
            _heatmap(),
            style={
                "display": "grid",
                "grid_template_columns": "1fr 1fr",
                "gap": "1px",
                "background": COLORS["rule"],
                "width": "100%",
            },
        ),
        _export_bar(),
        _table(),
        style={
            "background": COLORS["bg"],
            "color": COLORS["ink"],
            "font_family": FONTS["sans"],
            "min_height": "100vh",
            "width": "100%",
        },
    )


def index() -> rx.Component:
    return _dashboard()


def port_view() -> rx.Component:
    return _dashboard()


def grade_view() -> rx.Component:
    return _dashboard()


# ── App wiring ──────────────────────────────────────────────────────────────
app = rx.App(
    api_transformer=build_fastapi(),
    style={
        "background": COLORS["bg"],
        "font_family": FONTS["sans"],
    },
)
app.add_page(index, route="/", title="Bunker — Reflex")
app.add_page(
    port_view,
    route="/port/[port]",
    title="Bunker — Reflex (Port)",
    on_load=State.load_port_drill,
)
app.add_page(
    grade_view,
    route="/grade/[grade]",
    title="Bunker — Reflex (Grade)",
    on_load=State.load_grade_drill,
)
