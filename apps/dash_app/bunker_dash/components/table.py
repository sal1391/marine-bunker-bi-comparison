"""Sortable, paginated transactions table with red/green margin formatting."""
from __future__ import annotations

import pandas as pd
from dash import dash_table

from bunker_shared.style import COLORS, FONTS


COLUMNS = [
    {"name": "Date", "id": "date", "type": "datetime"},
    {"name": "Port", "id": "port"},
    {"name": "Grade", "id": "grade"},
    {"name": "Segment", "id": "customer_segment"},
    {"name": "Volume MT", "id": "volume_mt", "type": "numeric", "format": {"specifier": ",.0f"}},
    {"name": "Index $", "id": "index_price", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Cost $", "id": "cost", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Sell $", "id": "sell_price", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Margin/MT $", "id": "margin_per_mt", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Total Margin $", "id": "total_margin", "type": "numeric", "format": {"specifier": ",.0f"}},
]


def transactions_table() -> dash_table.DataTable:
    return dash_table.DataTable(
        id="bunker-table",
        columns=COLUMNS,
        page_size=25,
        page_action="native",
        sort_action="native",
        filter_action="native",
        filter_options={"placeholder_text": "filter…"},
        style_table={"overflowX": "auto", "fontFamily": FONTS["sans"]},
        style_cell={
            "fontFamily": FONTS["sans"],
            "fontSize": "11px",
            "padding": "6px 10px",
            "border": f"1px solid {COLORS['rule']}",
        },
        style_header={
            "backgroundColor": COLORS["bg_alt"],
            "fontWeight": "700",
            "fontSize": "9px",
            "textTransform": "uppercase",
            "letterSpacing": "1px",
            "color": COLORS["muted"],
        },
        style_filter={"backgroundColor": COLORS["bg_alt"]},
        style_data_conditional=[
            {
                "if": {"filter_query": "{margin_per_mt} > 0", "column_id": "margin_per_mt"},
                "color": COLORS["up"],
                "fontVariantNumeric": "tabular-nums",
            },
            {
                "if": {"filter_query": "{margin_per_mt} < 0", "column_id": "margin_per_mt"},
                "color": COLORS["down"],
                "fontVariantNumeric": "tabular-nums",
            },
        ],
    )


def df_to_records(df: pd.DataFrame) -> list[dict]:
    out = df.copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out.to_dict("records")
