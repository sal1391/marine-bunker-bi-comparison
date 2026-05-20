"""Shared FastAPI dependencies — typed filter parsing + KPI formatting helpers."""
from __future__ import annotations

from datetime import date
from typing import Annotated, Optional

from fastapi import Depends, Query

from bunker_shared.data import filter_data, get_data

from .models import FilterQuery


def filter_query(
    start: Annotated[Optional[date], Query(description="Inclusive start date (YYYY-MM-DD).")] = None,
    end: Annotated[Optional[date], Query(description="Inclusive end date (YYYY-MM-DD).")] = None,
    ports: Annotated[Optional[list[str]], Query(description="Repeat to multi-select ports.")] = None,
    grades: Annotated[Optional[list[str]], Query(description="Repeat to multi-select grades.")] = None,
    segments: Annotated[Optional[list[str]], Query(description="Repeat to multi-select segments.")] = None,
) -> FilterQuery:
    """Validate inbound query params into a ``FilterQuery``.

    Empty lists are normalised to ``None`` so an unsubmitted multi-select doesn't
    accidentally request zero rows.
    """
    return FilterQuery(
        start=start,
        end=end,
        ports=ports if ports else None,
        grades=grades if grades else None,
        segments=segments if segments else None,
    )


FilterDep = Annotated[FilterQuery, Depends(filter_query)]


def filtered_dataframe(fq: FilterDep):
    """Return the filtered dataframe for the current request."""
    return filter_data(get_data(), **fq.to_filter_kwargs())


def kpi_payload(k: dict) -> list[dict]:
    """Format the raw kpi dict into a list of card dicts the UI loops over.

    Mirrors the shape produced by Flask's ``kpi_payload`` so the template
    renders identically.
    """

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
    out: list[dict] = []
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
    """Paginate the dataframe into render-ready rows + pager metadata."""
    total = len(df)
    pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, pages))
    start = (page - 1) * page_size
    chunk = df.iloc[start:start + page_size]

    rows: list[dict] = []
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
