"""Views: class-based dashboard + function-based partial endpoints.

The parity endpoint reads directly from the shared dataframe (NOT the ORM)
to guarantee byte-identical CSV output across all comparison apps.
"""
from __future__ import annotations

from datetime import datetime

import plotly.io as pio
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_page
from django.views.generic import ListView, TemplateView

from bunker_shared._constants import END_DATE, GRADES, PORTS, SEGMENTS, START_DATE
from bunker_shared.data import filter_data, get_data, kpis

from .chart_builders import figure_grade_segment, figure_heatmap, figure_timeseries
from .forms import FilterForm, parse_filters_from_request


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _filtered_df(request: HttpRequest):
    """Apply the request's filter querystring to the shared dataframe."""
    df = get_data()
    return filter_data(df, **parse_filters_from_request(request))


def _kpi_payload(k: dict) -> list[dict]:
    """Shape kpi dict into a list the template loops over."""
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


# ─────────────────────────────────────────────────────────────────────────────
# Dashboard (class-based)
# ─────────────────────────────────────────────────────────────────────────────

class DashboardView(TemplateView):
    """Main dashboard page — renders the full layout with initial figure JSON."""

    template_name = "bunker_dashboard/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        request = self.request
        df = _filtered_df(request)

        ctx["form"] = FilterForm(request.GET or None)
        ctx["filter_qs"] = request.GET.urlencode()
        ctx["ports"] = PORTS
        ctx["grades"] = GRADES
        ctx["segments"] = SEGMENTS
        ctx["start_date"] = START_DATE.isoformat()
        ctx["end_date"] = END_DATE.isoformat()
        ctx["kpis"] = _kpi_payload(kpis(df))
        ctx["fig_timeseries"] = pio.to_json(figure_timeseries(df))
        ctx["fig_grade_segment"] = pio.to_json(figure_grade_segment(df))
        ctx["fig_heatmap"] = pio.to_json(figure_heatmap(df))
        ctx["rows"] = _table_rows(df, page=1, page_size=25)["rows"]
        ctx["tabs"] = ["Overview", "By Port", "By Grade", "Transactions"]
        ctx["active_tab"] = "Overview"
        return ctx


# ─────────────────────────────────────────────────────────────────────────────
# HTMX partials
# ─────────────────────────────────────────────────────────────────────────────

def kpis_partial(request: HttpRequest) -> HttpResponse:
    df = _filtered_df(request)
    return render(request, "bunker_dashboard/partials/kpis.html", {
        "kpis": _kpi_payload(kpis(df)),
    })


def timeseries_partial(request: HttpRequest) -> HttpResponse:
    df = _filtered_df(request)
    return render(request, "bunker_dashboard/partials/chart.html", {
        "div_id": "chart-timeseries",
        "fig_json": pio.to_json(figure_timeseries(df)),
    })


def grade_segment_partial(request: HttpRequest) -> HttpResponse:
    df = _filtered_df(request)
    return render(request, "bunker_dashboard/partials/chart.html", {
        "div_id": "chart-grade-segment",
        "fig_json": pio.to_json(figure_grade_segment(df)),
    })


@cache_page(60)
def heatmap_partial(request: HttpRequest) -> HttpResponse:
    """Heatmap partial — `@cache_page(60)` is the Django showcase extra.

    Cache key includes the querystring so different filter sets are cached
    separately.
    """
    df = _filtered_df(request)
    return render(request, "bunker_dashboard/partials/chart.html", {
        "div_id": "chart-heatmap",
        "fig_json": pio.to_json(figure_heatmap(df)),
    })


# ─────────────────────────────────────────────────────────────────────────────
# Transactions table (class-based)
# ─────────────────────────────────────────────────────────────────────────────

def _table_rows(df, *, page: int, page_size: int = 25) -> dict:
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


class TransactionsTablePartial(ListView):
    """ListView returning the paginated transactions table partial."""

    template_name = "bunker_dashboard/partials/table.html"
    paginate_by = 25
    context_object_name = "rows"

    def get_queryset(self):
        # ListView expects a queryset-like; we hand-roll pagination off the
        # dataframe instead since the parity invariant pins us to the shared
        # data layer.
        return []

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        df = _filtered_df(self.request)
        try:
            page = int(self.request.GET.get("page", "1"))
        except ValueError:
            page = 1
        ctx.update(_table_rows(df, page=page, page_size=25))
        ctx["filter_qs"] = self._filter_qs()
        return ctx

    def _filter_qs(self) -> str:
        """Querystring with `page` stripped — used to build page links."""
        qd = self.request.GET.copy()
        qd.pop("page", None)
        return qd.urlencode()


# ─────────────────────────────────────────────────────────────────────────────
# CSV export
# ─────────────────────────────────────────────────────────────────────────────

def export_csv(request: HttpRequest) -> HttpResponse:
    """Download a CSV of the currently-filtered transactions."""
    df = _filtered_df(request)
    csv = df.to_csv(index=False)
    fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
    resp = HttpResponse(csv, content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{fname}"'
    return resp


def parity_export(request: HttpRequest) -> HttpResponse:
    """Deterministic CSV endpoint matching the Dash app's contract.

    Query params (all optional, comma-separated):
      ports=A,B   grades=A,B   segments=A,B   start=YYYY-MM-DD   end=YYYY-MM-DD
    """
    df = get_data()
    filtered = filter_data(df, **parse_filters_from_request(request, parity_mode=True))
    return HttpResponse(filtered.to_csv(index=False), content_type="text/csv")
