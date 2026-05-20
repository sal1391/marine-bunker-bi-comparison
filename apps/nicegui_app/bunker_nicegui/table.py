"""Transactions table with conditional formatting + row-click drill-in dialog."""
from __future__ import annotations

import pandas as pd
from nicegui import ui

from bunker_shared.style import COLORS, FONTS


COLUMNS = [
    {"name": "date", "label": "Date", "field": "date", "sortable": True, "align": "left"},
    {"name": "port", "label": "Port", "field": "port", "sortable": True, "align": "left"},
    {"name": "grade", "label": "Grade", "field": "grade", "sortable": True, "align": "left"},
    {"name": "customer_segment", "label": "Segment", "field": "customer_segment",
     "sortable": True, "align": "left"},
    {"name": "volume_mt", "label": "Volume MT", "field": "volume_mt",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {maximumFractionDigits: 0})"},
    {"name": "index_price", "label": "Index $", "field": "index_price",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})"},
    {"name": "cost", "label": "Cost $", "field": "cost",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})"},
    {"name": "sell_price", "label": "Sell $", "field": "sell_price",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})"},
    {"name": "margin_per_mt", "label": "Margin/MT $", "field": "margin_per_mt",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})"},
    {"name": "total_margin", "label": "Total Margin $", "field": "total_margin",
     "sortable": True, "align": "right",
     ":format": "v => Number(v).toLocaleString('en-US', {maximumFractionDigits: 0})"},
]


def df_to_rows(df: pd.DataFrame) -> list[dict]:
    """Convert a transactions dataframe to a list of dicts NiceGUI can render."""
    if len(df) == 0:
        return []
    out = df.copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out["port"] = out["port"].astype(str)
    out["grade"] = out["grade"].astype(str)
    out["customer_segment"] = out["customer_segment"].astype(str)
    return out.to_dict("records")


def _open_row_dialog(row: dict) -> None:
    """Drill-in dialog showing every field of the clicked row, nicely formatted."""
    fmt_money = lambda v: f"${float(v):,.2f}"
    fmt_int = lambda v: f"{float(v):,.0f}"
    pairs = [
        ("Date", str(row.get("date", ""))),
        ("Port", str(row.get("port", ""))),
        ("Grade", str(row.get("grade", ""))),
        ("Segment", str(row.get("customer_segment", ""))),
        ("Volume MT", fmt_int(row.get("volume_mt", 0))),
        ("Index Price", fmt_money(row.get("index_price", 0))),
        ("Cost", fmt_money(row.get("cost", 0))),
        ("Sell Price", fmt_money(row.get("sell_price", 0))),
        ("Margin / MT", fmt_money(row.get("margin_per_mt", 0))),
        ("Total Margin", fmt_money(row.get("total_margin", 0))),
    ]
    with ui.dialog() as dialog, ui.card().style(
        f"min-width:420px; background:{COLORS['bg']}; border-radius:0; "
        f"border-top:3px solid {COLORS['accent']};"
    ):
        ui.label("Transaction Detail").style(
            f"font-family:{FONTS['serif']}; font-weight:700; font-size:14px; "
            f"margin-bottom:8px;"
        )
        with ui.grid(columns=2).style("gap:6px 18px; width:100%;"):
            for label, value in pairs:
                ui.label(label).style(
                    f"color:{COLORS['muted']}; font-size:9px; "
                    f"text-transform:uppercase; letter-spacing:1px; "
                    f"font-family:{FONTS['sans']};"
                )
                margin_color = ""
                if label in ("Margin / MT", "Total Margin"):
                    raw = float(row.get(
                        "margin_per_mt" if label == "Margin / MT" else "total_margin",
                        0,
                    ))
                    if raw > 0:
                        margin_color = f"color:{COLORS['up']};"
                    elif raw < 0:
                        margin_color = f"color:{COLORS['down']};"
                ui.label(value).style(
                    f"font-family:{FONTS['sans']}; font-size:12px; "
                    f"font-variant-numeric:tabular-nums; {margin_color}"
                )
        with ui.row().style("width:100%; justify-content:flex-end; margin-top:12px;"):
            ui.button("Close", on_click=dialog.close).props('flat dense')
    dialog.open()


def transactions_table(rows: list[dict]) -> ui.table:
    """Build a paginated, sortable transactions table with row-click drill-in."""
    table = ui.table(
        columns=COLUMNS,
        rows=rows,
        row_key="__idx",
        pagination={"rowsPerPage": 25, "page": 1, "sortBy": "date", "descending": True},
    ).style(
        f"font-family:{FONTS['sans']}; font-size:11px; "
        f"border:1px solid {COLORS['rule']}; border-radius:0; box-shadow:none;"
    ).classes('w-full')

    # Conditional formatting for the margin_per_mt column — uses a Quasar
    # body-cell slot so the colour is data-driven without writing any HTML.
    table.add_slot('body-cell-margin_per_mt', r'''
        <q-td :props="props">
          <span :style="{
            color: props.row.margin_per_mt > 0 ? "''' + COLORS['up'] + '''" :
                   props.row.margin_per_mt < 0 ? "''' + COLORS['down'] + '''" : "inherit",
            fontVariantNumeric: "tabular-nums"
          }">{{ Number(props.row.margin_per_mt).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) }}</span>
        </q-td>
    ''')

    # Row-click → open detail dialog
    table.on('rowClick', lambda e: _open_row_dialog(e.args[1]))
    return table
