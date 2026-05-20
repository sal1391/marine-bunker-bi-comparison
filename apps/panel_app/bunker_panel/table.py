"""Transactions table backed by ``pn.widgets.Tabulator``.

The Tabulator widget supports server-side pagination, sorting, and
per-cell conditional styling natively — no JS callbacks required.
"""
from __future__ import annotations

import pandas as pd
import panel as pn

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


# Bokeh/Tabulator number formatters per column (declared via ``formatters`` arg)
_FORMATTERS = {
    "volume_mt": {"type": "money", "decimal": ".", "thousand": ",", "precision": 0, "symbol": ""},
    "index_price": {"type": "money", "decimal": ".", "thousand": ",", "precision": 2, "symbol": ""},
    "cost": {"type": "money", "decimal": ".", "thousand": ",", "precision": 2, "symbol": ""},
    "sell_price": {"type": "money", "decimal": ".", "thousand": ",", "precision": 2, "symbol": ""},
    "margin_per_mt": {"type": "money", "decimal": ".", "thousand": ",", "precision": 2, "symbol": ""},
    "total_margin": {"type": "money", "decimal": ".", "thousand": ",", "precision": 0, "symbol": ""},
}


def _prep_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df[COLUMNS].copy() if len(df) else pd.DataFrame(columns=COLUMNS)
    if "date" in out.columns and len(out):
        out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    return out.rename(columns=TITLES)


def build_table(df: pd.DataFrame, *, page_size: int = 25) -> pn.widgets.Tabulator:
    """Create a Tabulator with red/green conditional formatting on Margin/MT."""
    prepped = _prep_df(df)
    margin_col = TITLES["margin_per_mt"]

    table = pn.widgets.Tabulator(
        prepped,
        page_size=page_size,
        pagination="local",
        sizing_mode="stretch_width",
        height=420,
        show_index=False,
        disabled=True,  # read-only
        formatters={col: _FORMATTERS[key] for key, col in TITLES.items() if key in _FORMATTERS},
        # Conditional cell styling — colour the Margin/MT cell red/green by sign
        stylesheets=[
            f"""
            .tabulator {{ font-family: {FONTS['sans']}; font-size: 11px; }}
            .tabulator .tabulator-header {{
                background: {COLORS['bg_alt']};
                color: {COLORS['muted']};
                font-size: 9px;
                text-transform: uppercase;
                letter-spacing: 1px;
                font-weight: 700;
            }}
            .tabulator .tabulator-row .tabulator-cell {{
                border-bottom: 1px solid {COLORS['rule']};
                padding: 6px 10px;
            }}
            """
        ],
    )

    # Per-row styler: green margin if > 0, red if < 0.
    def _highlight_margin(row: pd.Series) -> list[str]:
        out = [""] * len(row)
        try:
            idx = list(row.index).index(margin_col)
        except ValueError:
            return out
        val = row[margin_col]
        try:
            v = float(val)
        except (TypeError, ValueError):
            return out
        if v > 0:
            out[idx] = f"color: {COLORS['up']}; font-variant-numeric: tabular-nums;"
        elif v < 0:
            out[idx] = f"color: {COLORS['down']}; font-variant-numeric: tabular-nums;"
        return out

    table.style.apply(_highlight_margin, axis=1)
    return table


def update_table(table: pn.widgets.Tabulator, df: pd.DataFrame) -> None:
    """Swap the underlying frame in-place — re-applies the highlight rule."""
    table.value = _prep_df(df)
