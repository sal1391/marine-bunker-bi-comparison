"""Synthetic bunker-fuel transaction dataset and shaping helpers.

The dataset is generated exactly once with a fixed seed and persisted to
`data.parquet` next to this module so every app reads byte-identical bytes.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ._constants import (
    PORTS, GRADES, SEGMENTS, SEED, N_ROWS, START_DATE, END_DATE,
)

PARQUET_PATH: Path = Path(__file__).parent / "data.parquet"


# ── Pricing model knobs (deliberately simple) ─────────────────────────────────
# Each (port, grade) pair gets a baseline index price; segments shift the margin
# (Spot wider, Contract narrowest); grade shifts both baseline and avg margin.
_GRADE_BASE_PRICE = {"VLSFO": 600.0, "HSFO": 480.0, "MGO": 760.0}
_GRADE_MARGIN_BASE = {"VLSFO": 20.0, "HSFO": 14.0, "MGO": 32.0}
_PORT_PRICE_SHIFT = {
    "Singapore": +12, "Rotterdam": -3, "Fujairah": +18, "Houston": -8,
    "Panama":     -2, "Gibraltar": +4, "Algeciras":  -6, "Hong Kong": +10,
}
_SEGMENT_MARGIN_MULT = {"Spot": 1.40, "Contract": 0.65, "Reseller": 1.00}


def _generate() -> pd.DataFrame:
    """Pure data generation. No I/O. Deterministic given SEED."""
    rng = np.random.default_rng(SEED)
    n = N_ROWS

    span_days = (END_DATE - START_DATE).days
    day_offsets = rng.integers(0, span_days + 1, size=n)
    dates = [START_DATE + timedelta(days=int(d)) for d in day_offsets]

    port_idx = rng.integers(0, len(PORTS), size=n)
    grade_idx = rng.integers(0, len(GRADES), size=n)
    seg_idx = rng.integers(0, len(SEGMENTS), size=n)

    ports = [PORTS[i] for i in port_idx]
    grades = [GRADES[i] for i in grade_idx]
    segments = [SEGMENTS[i] for i in seg_idx]

    # Lognormal volume capped to [50, 5000] MT
    raw_vol = rng.lognormal(mean=6.5, sigma=0.6, size=n)
    volume_mt = np.clip(np.round(raw_vol, 1), 50.0, 5000.0)

    # Index price: grade base + port shift + smooth time trend + noise
    t_norm = day_offsets / max(span_days, 1)
    trend = 1.0 + 0.08 * np.sin(2 * np.pi * t_norm) + 0.03 * t_norm
    grade_base = np.array([_GRADE_BASE_PRICE[g] for g in grades])
    port_shift = np.array([_PORT_PRICE_SHIFT[p] for p in ports])
    noise = rng.normal(0, 8.0, size=n)
    index_price = np.round(grade_base * trend + port_shift + noise, 2)

    # Cost = index + small bid/ask noise (positive on average — supplier markup)
    cost = np.round(index_price * (1.0 + rng.normal(0.004, 0.003, size=n)), 2)

    # Margin: grade-base margin × segment multiplier + noise (can go negative)
    g_margin = np.array([_GRADE_MARGIN_BASE[g] for g in grades])
    s_mult = np.array([_SEGMENT_MARGIN_MULT[s] for s in segments])
    margin_per_mt = np.round(g_margin * s_mult + rng.normal(0, 6.0, size=n), 2)
    sell_price = np.round(cost + margin_per_mt, 2)
    # Intentionally NOT rounded — the test invariant
    # `total_margin == margin_per_mt * volume_mt` must hold exactly.
    total_margin = margin_per_mt * volume_mt

    df = pd.DataFrame({
        # `datetime64[ms]` survives parquet round-trip without dtype drift.
        "date": pd.to_datetime(dates).astype("datetime64[ms]"),
        "port": pd.Categorical(ports, categories=PORTS, ordered=False),
        "grade": pd.Categorical(grades, categories=GRADES, ordered=False),
        "volume_mt": volume_mt,
        "index_price": index_price,
        "sell_price": sell_price,
        "cost": cost,
        "customer_segment": pd.Categorical(segments, categories=SEGMENTS, ordered=False),
        "margin_per_mt": margin_per_mt,
        "total_margin": total_margin,
    })

    # Stable ordering for reproducibility across pandas versions
    df = df.sort_values(["date", "port", "grade"]).reset_index(drop=True)
    return df


@lru_cache(maxsize=1)
def get_data() -> pd.DataFrame:
    """Return the full transaction dataset.

    First call: generate the dataframe and write it to `PARQUET_PATH`.
    Subsequent calls (this process): in-memory cache.
    Subsequent calls (new process): read parquet from disk.
    """
    if PARQUET_PATH.exists():
        return pd.read_parquet(PARQUET_PATH)
    df = _generate()
    PARQUET_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PARQUET_PATH, index=False)
    return df


def filter_data(
    df: pd.DataFrame,
    date_range: tuple[date, date] | None = None,
    ports: list[str] | None = None,
    grades: list[str] | None = None,
    segments: list[str] | None = None,
) -> pd.DataFrame:
    """Apply optional filters to a copy of `df`.

    Semantics:
      - None for any param: that dimension is not filtered.
      - Empty list for a categorical param: explicitly select nothing → 0 rows.
      - Date range is inclusive on both ends.
    """
    out = df
    if date_range is not None:
        start, end = date_range
        mask = (out["date"].dt.date >= start) & (out["date"].dt.date <= end)
        out = out[mask]
    if ports is not None:
        out = out[out["port"].isin(ports)]
    if grades is not None:
        out = out[out["grade"].isin(grades)]
    if segments is not None:
        out = out[out["customer_segment"].isin(segments)]
    return out.reset_index(drop=True)


def _safe_pct(curr: float, prev: float) -> float:
    if prev == 0:
        return 0.0
    return float((curr - prev) / prev * 100.0)


def kpis(df: pd.DataFrame) -> dict:
    """Aggregate KPIs for the filtered dataframe.

    Deltas compare against the equivalently-sized window immediately preceding
    the current window in the FULL (unfiltered) dataset. If the current window
    spans all available history (or `df` is empty), deltas are 0.0.
    """
    if len(df) == 0:
        return {
            "total_volume_mt": 0.0,
            "total_margin": 0.0,
            "avg_margin_per_mt": 0.0,
            "n_tx": 0,
            "total_volume_delta_pct": 0.0,
            "total_margin_delta_pct": 0.0,
            "avg_margin_per_mt_delta_pct": 0.0,
        }

    total_volume = float(df["volume_mt"].sum())
    total_margin = float(df["total_margin"].sum())
    avg_margin = total_margin / total_volume if total_volume else 0.0
    n_tx = int(len(df))

    # Prior window: same length, shifted back by its own duration
    full = get_data()
    cur_start = df["date"].min()
    cur_end = df["date"].max()
    duration = cur_end - cur_start
    if duration.days <= 0:
        prior = full.iloc[0:0]
    else:
        prior_start = cur_start - duration - pd.Timedelta(days=1)
        prior_end = cur_start - pd.Timedelta(days=1)
        if prior_end < full["date"].min():
            prior = full.iloc[0:0]
        else:
            prior = full[(full["date"] >= prior_start) & (full["date"] <= prior_end)]

    if len(prior) == 0:
        return {
            "total_volume_mt": total_volume,
            "total_margin": total_margin,
            "avg_margin_per_mt": avg_margin,
            "n_tx": n_tx,
            "total_volume_delta_pct": 0.0,
            "total_margin_delta_pct": 0.0,
            "avg_margin_per_mt_delta_pct": 0.0,
        }

    p_volume = float(prior["volume_mt"].sum())
    p_margin = float(prior["total_margin"].sum())
    p_avg = p_margin / p_volume if p_volume else 0.0

    return {
        "total_volume_mt": total_volume,
        "total_margin": total_margin,
        "avg_margin_per_mt": avg_margin,
        "n_tx": n_tx,
        "total_volume_delta_pct": _safe_pct(total_volume, p_volume),
        "total_margin_delta_pct": _safe_pct(total_margin, p_margin),
        "avg_margin_per_mt_delta_pct": _safe_pct(avg_margin, p_avg),
    }


def timeseries(df: pd.DataFrame) -> pd.DataFrame:
    """Long-format daily margin by port.

    Columns: date (datetime), port (str), daily_margin (float).
    Sorted by (date, port). Returns empty (typed) frame for empty input.
    """
    if len(df) == 0:
        return pd.DataFrame({
            "date": pd.Series(dtype="datetime64[ns]"),
            "port": pd.Series(dtype="object"),
            "daily_margin": pd.Series(dtype="float64"),
        })
    grouped = (
        df.groupby([df["date"].dt.normalize(), "port"], observed=True)["total_margin"]
        .sum()
        .reset_index()
    )
    grouped.columns = ["date", "port", "daily_margin"]
    grouped["port"] = grouped["port"].astype(str)
    return grouped.sort_values(["date", "port"]).reset_index(drop=True)


def by_grade_segment(df: pd.DataFrame) -> pd.DataFrame:
    """Total margin pivoted as grade (rows) × customer_segment (cols).

    Always returns the full GRADES × SEGMENTS grid (zero-filled), so charts
    have stable axes regardless of which categories are present.
    """
    pivot = (
        df.pivot_table(
            index="grade", columns="customer_segment",
            values="total_margin", aggfunc="sum",
            observed=False, fill_value=0.0,
        )
        if len(df) > 0
        else pd.DataFrame(0.0, index=GRADES, columns=SEGMENTS)
    )
    # Force complete index/columns and stable order
    pivot = pivot.reindex(index=GRADES, columns=SEGMENTS, fill_value=0.0)
    return pivot


def port_grade_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    """Average margin per metric ton, pivoted as port (rows) × grade (cols).

    Always returns the full PORTS × GRADES grid, zero-filled where the
    filter excludes a combo, so chart axes remain stable.
    """
    if len(df) == 0:
        return pd.DataFrame(0.0, index=PORTS, columns=GRADES)
    pivot = df.pivot_table(
        index="port", columns="grade",
        values="margin_per_mt", aggfunc="mean",
        observed=False, fill_value=0.0,
    )
    return pivot.reindex(index=PORTS, columns=GRADES, fill_value=0.0)
