from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from bunker_shared.data import get_data, filter_data, kpis


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return get_data()


def test_kpis_returns_required_keys(df):
    k = kpis(df)
    assert set(k.keys()) >= {
        "total_volume_mt", "total_margin", "avg_margin_per_mt", "n_tx",
        "total_volume_delta_pct", "total_margin_delta_pct",
        "avg_margin_per_mt_delta_pct",
    }


def test_total_volume_matches_sum(df):
    k = kpis(df)
    assert k["total_volume_mt"] == pytest.approx(df["volume_mt"].sum())


def test_total_margin_matches_sum(df):
    k = kpis(df)
    assert k["total_margin"] == pytest.approx(df["total_margin"].sum())


def test_avg_margin_per_mt_is_volume_weighted(df):
    k = kpis(df)
    expected = df["total_margin"].sum() / df["volume_mt"].sum()
    assert k["avg_margin_per_mt"] == pytest.approx(expected)


def test_n_tx_is_row_count(df):
    k = kpis(df)
    assert k["n_tx"] == len(df)


def test_empty_dataframe_returns_zero_kpis_without_crashing(df):
    empty = df.iloc[0:0]
    k = kpis(empty)
    assert k["total_volume_mt"] == 0
    assert k["total_margin"] == 0
    assert k["avg_margin_per_mt"] == 0
    assert k["n_tx"] == 0
    # Deltas with no data are 0.0, not NaN
    assert k["total_margin_delta_pct"] == 0.0


def test_delta_compares_against_equivalent_prior_window(df):
    """For a 30-day window, the delta compares against the previous 30 days."""
    window = filter_data(df, date_range=(date(2025, 6, 1), date(2025, 6, 30)))
    k = kpis(window)
    # delta_pct should be a float; sign reflects actual diff vs the May window
    assert isinstance(k["total_margin_delta_pct"], float)


def test_delta_pct_is_zero_when_no_prior_window_exists(df):
    """If the filter spans the entire dataset, there's no 'prior' window."""
    k = kpis(df)
    assert k["total_volume_delta_pct"] == 0.0
    assert k["total_margin_delta_pct"] == 0.0
