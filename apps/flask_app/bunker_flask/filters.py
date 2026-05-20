"""Querystring → ``filter_data`` kwargs and shared shaping helpers.

Two parsing modes:
- ``form`` (default): repeated ``?ports=A&ports=B`` style (HTMX form submits).
- ``parity``: comma-joined ``?ports=A,B`` style (matches the parity contract).
"""
from __future__ import annotations

from datetime import date
from typing import Any

from flask import Request


def parse_filters(request: Request, *, parity_mode: bool = False) -> dict[str, Any]:
    """Return kwargs suitable for ``bunker_shared.data.filter_data``."""
    g = request.args

    def _list(name: str) -> list[str] | None:
        if parity_mode:
            raw = g.get(name)
            if raw is None:
                return None
            return raw.split(",")
        vals = g.getlist(name)
        return vals if vals else None

    start = g.get("start")
    end = g.get("end")
    dr: tuple[date, date] | None = None
    if start and end:
        try:
            dr = (date.fromisoformat(start[:10]), date.fromisoformat(end[:10]))
        except ValueError:
            dr = None

    return {
        "date_range": dr,
        "ports": _list("ports"),
        "grades": _list("grades"),
        "segments": _list("segments"),
    }


def kpi_payload(k: dict) -> list[dict]:
    """Shape the kpi dict into the list the template loops over."""
    def _arrow(pct: float) -> tuple[str, str]:
        if pct > 0.05:
            return ("▲", "up")
        if pct < -0.05:
            return ("▼", "down")
        return ("—", "flat")

    def _fmt(value: float, mode: str) -> str:
        if mode == "volume":
            return f"{value:,.0f}"
        if mode == "money":
            if abs(value) >= 1_000_000:
                return f"${value/1_000_000:,.2f}M"
            return f"${value:,.0f}"
        if mode == "per_mt":
            return f"${value:,.2f}"
        if mode == "int":
            return f"{int(value):,}"
        return str(value)

    cards = [
        ("Total Volume", _fmt(k["total_volume_mt"], "volume"),
         k["total_volume_delta_pct"], "MT"),
        ("Total Margin", _fmt(k["total_margin"], "money"),
         k["total_margin_delta_pct"], ""),
        ("Avg Margin / MT", _fmt(k["avg_margin_per_mt"], "per_mt"),
         k["avg_margin_per_mt_delta_pct"], ""),
        ("Transactions", _fmt(k["n_tx"], "int"), 0.0, ""),
    ]
    out = []
    for label, value, delta_pct, unit in cards:
        arrow, kind = _arrow(delta_pct)
        out.append({
            "label": label,
            "value": value,
            "unit": unit,
            "arrow": arrow,
            "delta_kind": kind,
            "delta_pct": f"{delta_pct:+.1f}%",
        })
    return out


def table_rows(df, *, page: int, page_size: int = 25) -> dict:
    """Paginate the filtered dataframe and render row dicts for the table."""
    total = len(df)
    pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, pages))
    start = (page - 1) * page_size
    chunk = df.iloc[start:start + page_size]

    rows = []
    for _, r in chunk.iterrows():
        rows.append({
            "date": r["date"].strftime("%Y-%m-%d"),
            "port": str(r["port"]),
            "grade": str(r["grade"]),
            "segment": str(r["customer_segment"]),
            "volume_mt": f"{r['volume_mt']:,.0f}",
            "index_price": f"{r['index_price']:,.2f}",
            "cost": f"{r['cost']:,.2f}",
            "sell_price": f"{r['sell_price']:,.2f}",
            "margin_per_mt": f"{r['margin_per_mt']:,.2f}",
            "margin_per_mt_raw": float(r["margin_per_mt"]),
            "total_margin": f"{r['total_margin']:,.0f}",
        })
    return {
        "rows": rows,
        "page": page,
        "pages": pages,
        "total": total,
        "has_prev": page > 1,
        "has_next": page < pages,
        "prev_page": page - 1,
        "next_page": page + 1,
    }
