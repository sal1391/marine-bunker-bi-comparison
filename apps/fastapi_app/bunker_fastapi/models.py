"""Pydantic models — the typed contract surfaced in Swagger UI at /docs.

These models do double duty:
- Validate inbound query strings into ``filter_data`` kwargs.
- Annotate response payloads so OpenAPI renders accurate schemas.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from bunker_shared._constants import GRADES, PORTS, SEGMENTS


class FilterQuery(BaseModel):
    """Common filter contract shared by every dashboard endpoint."""

    start: Optional[date] = Field(
        default=None,
        description="Inclusive start of the date window (YYYY-MM-DD).",
        examples=["2025-01-01"],
    )
    end: Optional[date] = Field(
        default=None,
        description="Inclusive end of the date window (YYYY-MM-DD).",
        examples=["2025-12-31"],
    )
    ports: Optional[list[str]] = Field(
        default=None,
        description=f"Subset of ports. Allowed: {PORTS}.",
        examples=[["Singapore", "Rotterdam"]],
    )
    grades: Optional[list[str]] = Field(
        default=None,
        description=f"Subset of grades. Allowed: {GRADES}.",
        examples=[["VLSFO"]],
    )
    segments: Optional[list[str]] = Field(
        default=None,
        description=f"Subset of customer segments. Allowed: {SEGMENTS}.",
        examples=[["Spot", "Contract"]],
    )

    @field_validator("ports")
    @classmethod
    def _check_ports(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is None:
            return None
        for p in v:
            if p not in PORTS:
                raise ValueError(f"unknown port: {p!r}. Allowed: {PORTS}")
        return v

    @field_validator("grades")
    @classmethod
    def _check_grades(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is None:
            return None
        for g in v:
            if g not in GRADES:
                raise ValueError(f"unknown grade: {g!r}. Allowed: {GRADES}")
        return v

    @field_validator("segments")
    @classmethod
    def _check_segments(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is None:
            return None
        for s in v:
            if s not in SEGMENTS:
                raise ValueError(f"unknown segment: {s!r}. Allowed: {SEGMENTS}")
        return v

    def to_filter_kwargs(self) -> dict[str, Any]:
        """Translate into the kwargs accepted by ``bunker_shared.data.filter_data``."""
        dr: tuple[date, date] | None = None
        if self.start and self.end:
            dr = (self.start, self.end)
        return {
            "date_range": dr,
            "ports": self.ports,
            "grades": self.grades,
            "segments": self.segments,
        }


class KPIResponse(BaseModel):
    """The typed shape of the seven-key dict produced by ``bunker_shared.data.kpis``."""

    total_volume_mt: float = Field(description="Sum of volume (MT) across the filter window.")
    total_margin: float = Field(description="Sum of total_margin across the filter window.")
    avg_margin_per_mt: float = Field(description="Volume-weighted average margin per MT.")
    n_tx: int = Field(description="Transaction count within the filter window.")
    total_volume_delta_pct: float = Field(description="% change vs the prior equal-length window.")
    total_margin_delta_pct: float = Field(description="% change vs the prior equal-length window.")
    avg_margin_per_mt_delta_pct: float = Field(description="% change vs the prior equal-length window.")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "total_volume_mt": 3_456_789.0,
                    "total_margin": 12_345_678.9,
                    "avg_margin_per_mt": 3.57,
                    "n_tx": 5000,
                    "total_volume_delta_pct": 0.0,
                    "total_margin_delta_pct": 0.0,
                    "avg_margin_per_mt_delta_pct": 0.0,
                }
            ]
        }
    }


class KPICard(BaseModel):
    """A single formatted KPI card for the dashboard UI."""

    label: str
    value: str
    unit: str
    arrow: str
    delta_kind: str
    delta_pct: str


class FigureResponse(BaseModel):
    """Thin wrapper around a Plotly figure's serialised JSON.

    Plotly's `to_json` already round-trips through `plotly.io.from_json`, so the
    public schema is intentionally open (``data`` / ``layout``).
    """

    data: list[dict[str, Any]] = Field(default_factory=list, description="Plotly trace list.")
    layout: dict[str, Any] = Field(default_factory=dict, description="Plotly layout dict.")


class TransactionRow(BaseModel):
    """One row of the paginated transactions table.

    All numeric fields are returned as locale-formatted strings (``"1,234.56"``)
    so the UI can drop them straight into a table cell. Use the CSV export if
    you need raw numerics.
    """

    date: str = Field(description="Transaction date (YYYY-MM-DD).", examples=["2025-06-14"])
    port: str
    grade: str
    segment: str
    volume_mt: str = Field(description="Volume in metric tons, locale-formatted.")
    index_price: str = Field(description="Index price, locale-formatted.")
    cost: str = Field(description="Cost, locale-formatted.")
    sell_price: str = Field(description="Sell price, locale-formatted.")
    margin_per_mt: str = Field(description="Margin per MT, locale-formatted.")
    total_margin: str = Field(description="Total margin, locale-formatted.")


class TableResponse(BaseModel):
    """Paginated transactions response."""

    rows: list[TransactionRow]
    page: int
    pages: int
    total: int
    has_prev: bool
    has_next: bool
    prev_page: int
    next_page: int


class DashboardAggregate(BaseModel):
    """Aggregate payload returned by ``GET /api/dashboard`` (asyncio.gather)."""

    kpis: KPIResponse
    timeseries: FigureResponse
    grade_segment: FigureResponse
    heatmap: FigureResponse
