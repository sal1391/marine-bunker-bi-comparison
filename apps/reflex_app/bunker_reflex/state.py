"""Reactive state for the Reflex Bunker dashboard.

Reflex compiles ``rx.var`` computed properties to reactive subscriptions on
the frontend. Whenever a base var (date range, selected ports/grades/etc.)
changes, every dependent computed var re-runs and any component that reads
it re-renders.

Because Reflex computed-var return types are constrained to JSON-serialisable
shapes (list/dict/str/int/float/bool) we hold the in-memory DataFrame on the
state object but only expose JSON-shaped views (list-of-dicts) to the UI.
"""
from __future__ import annotations

import io
from datetime import date as _date, datetime
from typing import Any

import pandas as pd
import reflex as rx

from bunker_shared._constants import (
    PORTS, GRADES, SEGMENTS, START_DATE, END_DATE,
)
from bunker_shared.data import (
    get_data, filter_data, kpis, timeseries,
    by_grade_segment, port_grade_heatmap,
)


def _format_money(value: float) -> str:
    """$1.23M / $4,567 formatting for KPI cards."""
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:,.2f}M"
    return f"${value:,.0f}"


def _delta_glyph(pct: float) -> str:
    if pct > 0.05:
        return "UP"
    if pct < -0.05:
        return "DOWN"
    return "FLAT"


def _parse_date(value: str | None) -> _date | None:
    if not value:
        return None
    try:
        return _date.fromisoformat(value[:10])
    except (ValueError, TypeError):
        return None


class State(rx.State):
    """Top-level reactive state.

    All UI-facing data is exposed as ``rx.var`` computed properties so the
    frontend automatically re-renders when filters change.
    """

    # ── Base reactive vars (set by user input) ───────────────────────────
    start_date: str = START_DATE.isoformat()
    end_date: str = END_DATE.isoformat()
    selected_ports: list[str] = list(PORTS)
    selected_grades: list[str] = list(GRADES)
    selected_segments: list[str] = list(SEGMENTS)

    # Drill-in from /port/[port] or /grade/[grade] dynamic routes
    drill_port: str = ""
    drill_grade: str = ""

    # Live clock string (driven by rx.moment in the header — no Python tick
    # required) and a session-scoped uploaded-rows cache. The uploaded CSV
    # rows are NOT used by the parity endpoint — that always reads
    # ``bunker_shared.get_data()`` directly.
    uploaded_rows: list[dict] = []
    upload_message: str = ""

    # ── Helpers (NOT computed vars; called by other computed vars) ───────
    def _build_filtered(self) -> pd.DataFrame:
        df = get_data()
        # Merge any session-uploaded rows BEFORE filtering
        if self.uploaded_rows:
            extra = pd.DataFrame(self.uploaded_rows)
            # Coerce dtypes so concat doesn't blow up
            if "date" in extra.columns:
                extra["date"] = pd.to_datetime(
                    extra["date"], errors="coerce"
                ).astype("datetime64[ms]")
            for c in ("volume_mt", "index_price", "sell_price", "cost",
                     "margin_per_mt", "total_margin"):
                if c in extra.columns:
                    extra[c] = pd.to_numeric(extra[c], errors="coerce")
            # Concat only columns that exist in both
            extra = extra[[c for c in df.columns if c in extra.columns]]
            df = pd.concat([df, extra], ignore_index=True)
        dr = None
        s = _parse_date(self.start_date)
        e = _parse_date(self.end_date)
        if s and e:
            dr = (s, e)
        out = filter_data(
            df,
            date_range=dr,
            ports=list(self.selected_ports) if self.selected_ports is not None else None,
            grades=list(self.selected_grades) if self.selected_grades is not None else None,
            segments=list(self.selected_segments) if self.selected_segments is not None else None,
        )
        if self.drill_port:
            out = out[out["port"].astype(str) == self.drill_port]
        if self.drill_grade:
            out = out[out["grade"].astype(str) == self.drill_grade]
        return out.reset_index(drop=True)

    # ── Computed vars consumed by the UI ─────────────────────────────────
    @rx.var(cache=True)
    def n_rows(self) -> int:
        return int(len(self._build_filtered()))

    @rx.var(cache=True)
    def kpi_volume(self) -> str:
        k = kpis(self._build_filtered())
        return f"{k['total_volume_mt']:,.0f}"

    @rx.var(cache=True)
    def kpi_volume_delta(self) -> str:
        k = kpis(self._build_filtered())
        return f"{k['total_volume_delta_pct']:+.1f}%"

    @rx.var(cache=True)
    def kpi_volume_dir(self) -> str:
        k = kpis(self._build_filtered())
        return _delta_glyph(k["total_volume_delta_pct"])

    @rx.var(cache=True)
    def kpi_margin(self) -> str:
        k = kpis(self._build_filtered())
        return _format_money(k["total_margin"])

    @rx.var(cache=True)
    def kpi_margin_delta(self) -> str:
        k = kpis(self._build_filtered())
        return f"{k['total_margin_delta_pct']:+.1f}%"

    @rx.var(cache=True)
    def kpi_margin_dir(self) -> str:
        k = kpis(self._build_filtered())
        return _delta_glyph(k["total_margin_delta_pct"])

    @rx.var(cache=True)
    def kpi_avg(self) -> str:
        k = kpis(self._build_filtered())
        return f"${k['avg_margin_per_mt']:,.2f}"

    @rx.var(cache=True)
    def kpi_avg_delta(self) -> str:
        k = kpis(self._build_filtered())
        return f"{k['avg_margin_per_mt_delta_pct']:+.1f}%"

    @rx.var(cache=True)
    def kpi_avg_dir(self) -> str:
        k = kpis(self._build_filtered())
        return _delta_glyph(k["avg_margin_per_mt_delta_pct"])

    @rx.var(cache=True)
    def kpi_count(self) -> str:
        k = kpis(self._build_filtered())
        return f"{int(k['n_tx']):,}"

    @rx.var(cache=True)
    def timeseries_data(self) -> list[dict]:
        """Wide-format records for ``rx.recharts.line_chart``.

        Each record: ``{"date": "YYYY-MM-DD", "<Port1>": 1234.5, ...}``
        """
        ts = timeseries(self._build_filtered())
        if len(ts) == 0:
            return []
        # Pivot long -> wide
        wide = ts.pivot_table(
            index="date", columns="port",
            values="daily_margin", aggfunc="sum", fill_value=0.0,
        )
        wide = wide.reset_index()
        wide["date"] = wide["date"].dt.strftime("%Y-%m-%d")
        return wide.to_dict("records")

    @rx.var(cache=True)
    def timeseries_ports(self) -> list[str]:
        """Ports actually present in the current filtered slice (for legend)."""
        ts = timeseries(self._build_filtered())
        if len(ts) == 0:
            return []
        return sorted(ts["port"].unique().tolist())

    @rx.var(cache=True)
    def grade_segment_data(self) -> list[dict]:
        """Records for ``rx.recharts.bar_chart`` — one row per grade."""
        pivot = by_grade_segment(self._build_filtered())
        out = []
        for grade in pivot.index:
            row: dict[str, Any] = {"grade": str(grade)}
            for seg in pivot.columns:
                row[str(seg)] = float(pivot.loc[grade, seg])
            out.append(row)
        return out

    @rx.var(cache=True)
    def heatmap_cells(self) -> list[dict]:
        """Records driving the custom port × grade grid heatmap.

        Each cell: ``{"port": ..., "grade": ..., "value": float, "color": "#rrggbb"}``
        """
        pivot = port_grade_heatmap(self._build_filtered())
        z = pivot.values
        abs_max = max(abs(float(z.min())), abs(float(z.max())), 1.0)
        cells: list[dict] = []
        for port in pivot.index:
            for grade in pivot.columns:
                v = float(pivot.loc[port, grade])
                ratio = max(min(v / abs_max, 1.0), -1.0)
                cells.append({
                    "port": str(port),
                    "grade": str(grade),
                    "value": v,
                    "value_label": f"${v:,.2f}",
                    "color": _heat_color(ratio),
                })
        return cells

    @rx.var(cache=True)
    def heatmap_ports(self) -> list[str]:
        return list(PORTS)

    @rx.var(cache=True)
    def heatmap_grades(self) -> list[str]:
        return list(GRADES)

    @rx.var(cache=True)
    def table_rows(self) -> list[dict]:
        """First 200 rows of the filtered slice, formatted for display."""
        df = self._build_filtered().head(200).copy()
        if len(df) == 0:
            return []
        df["date"] = df["date"].dt.strftime("%Y-%m-%d")
        for c in ("port", "grade", "customer_segment"):
            df[c] = df[c].astype(str)
        # Pre-format numeric columns for display so we don't need conditionals
        # in the Reflex JSX layer.
        df["volume_mt_fmt"] = df["volume_mt"].map(lambda v: f"{v:,.0f}")
        df["index_price_fmt"] = df["index_price"].map(lambda v: f"${v:,.2f}")
        df["cost_fmt"] = df["cost"].map(lambda v: f"${v:,.2f}")
        df["sell_price_fmt"] = df["sell_price"].map(lambda v: f"${v:,.2f}")
        df["margin_per_mt_fmt"] = df["margin_per_mt"].map(lambda v: f"${v:,.2f}")
        df["total_margin_fmt"] = df["total_margin"].map(lambda v: f"${v:,.0f}")
        df["margin_pos"] = df["margin_per_mt"] >= 0
        return df.to_dict("records")

    @rx.var(cache=True)
    def drill_label(self) -> str:
        bits = [b for b in (self.drill_port, self.drill_grade) if b]
        return " · ".join(bits)

    @rx.var(cache=True)
    def has_drill(self) -> bool:
        return bool(self.drill_port) or bool(self.drill_grade)

    @rx.var(cache=True)
    def upload_count(self) -> int:
        return len(self.uploaded_rows)

    # ── Event handlers ───────────────────────────────────────────────────
    @rx.event
    def set_start_date(self, value: str):
        self.start_date = value

    @rx.event
    def set_end_date(self, value: str):
        self.end_date = value

    @rx.event
    def set_selected_ports(self, value: list[str]):
        self.selected_ports = value

    @rx.event
    def set_selected_grades(self, value: list[str]):
        self.selected_grades = value

    @rx.event
    def set_selected_segments(self, value: list[str]):
        self.selected_segments = value

    @rx.event
    def toggle_port(self, port: str):
        if port in self.selected_ports:
            self.selected_ports = [p for p in self.selected_ports if p != port]
        else:
            self.selected_ports = self.selected_ports + [port]

    @rx.event
    def toggle_grade(self, grade: str):
        if grade in self.selected_grades:
            self.selected_grades = [g for g in self.selected_grades if g != grade]
        else:
            self.selected_grades = self.selected_grades + [grade]

    @rx.event
    def toggle_segment(self, seg: str):
        if seg in self.selected_segments:
            self.selected_segments = [s for s in self.selected_segments if s != seg]
        else:
            self.selected_segments = self.selected_segments + [seg]

    @rx.event
    def clear_drill(self):
        self.drill_port = ""
        self.drill_grade = ""

    @rx.event
    def set_drill_port(self, port: str):
        self.drill_port = port
        self.drill_grade = ""

    @rx.event
    def set_drill_grade(self, grade: str):
        self.drill_grade = grade
        self.drill_port = ""

    @rx.event
    async def handle_upload(self, files: list[rx.UploadFile]):
        """Parse uploaded CSV and merge into the in-memory view."""
        for f in files:
            try:
                raw = await f.read()
                df = pd.read_csv(io.BytesIO(raw))
                rows = df.to_dict("records")
                self.uploaded_rows = self.uploaded_rows + rows
                fname = getattr(f, "name", None) or getattr(f, "filename", "upload.csv")
                self.upload_message = f"Loaded {len(rows)} rows from {fname}"
            except Exception as exc:  # noqa: BLE001
                self.upload_message = f"Upload failed: {exc!s}"

    @rx.event
    def clear_upload(self):
        self.uploaded_rows = []
        self.upload_message = ""

    @rx.event
    def trigger_export(self):
        """Open the parity-export URL in the browser as a download.

        Uses the backend port (where the FastAPI route lives) directly so the
        bytes we hand the user are the exact same bytes the parity test
        verifies.
        """
        from urllib.parse import urlencode
        qs = urlencode({
            "ports": ",".join(self.selected_ports) if self.selected_ports else "",
            "grades": ",".join(self.selected_grades) if self.selected_grades else "",
            "segments": ",".join(self.selected_segments) if self.selected_segments else "",
            "start": self.start_date,
            "end": self.end_date,
        })
        return rx.redirect(f"http://127.0.0.1:8505/parity/export?{qs}", is_external=True)

    # ── on_load handlers for the dynamic /port/[port] etc. routes ────────
    @rx.event
    def load_port_drill(self):
        # Reflex exposes dynamic path params as state vars matching the
        # bracketed name, on the *router* state. We read them here.
        try:
            port = self.router.url.path.split("/port/")[-1]
        except AttributeError:  # older API surface
            port = ""
        port = (port or "").rstrip("/")
        if port and port in PORTS:
            self.selected_ports = [port]
            self.drill_port = port
            self.drill_grade = ""

    @rx.event
    def load_grade_drill(self):
        try:
            grade = self.router.url.path.split("/grade/")[-1]
        except AttributeError:
            grade = ""
        grade = (grade or "").rstrip("/")
        if grade and grade in GRADES:
            self.selected_grades = [grade]
            self.drill_grade = grade
            self.drill_port = ""


def _heat_color(ratio: float) -> str:
    """Linear interpolation between brand down / white / up by ratio in [-1,1]."""
    # Anchor stops match the Plotly heatmap colourscale used by other apps
    down = (0xc5, 0x28, 0x3d)   # #c5283d
    mid = (0xff, 0xff, 0xff)    # #ffffff
    up = (0x0a, 0x87, 0x54)     # #0a8754
    if ratio >= 0:
        t = ratio
        r = int(mid[0] + (up[0] - mid[0]) * t)
        g = int(mid[1] + (up[1] - mid[1]) * t)
        b = int(mid[2] + (up[2] - mid[2]) * t)
    else:
        t = -ratio
        r = int(mid[0] + (down[0] - mid[0]) * t)
        g = int(mid[1] + (down[1] - mid[1]) * t)
        b = int(mid[2] + (down[2] - mid[2]) * t)
    return f"#{r:02x}{g:02x}{b:02x}"
