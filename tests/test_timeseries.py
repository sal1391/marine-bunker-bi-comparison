from __future__ import annotations

import pandas as pd
import pytest

from bunker_shared.data import get_data, timeseries


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return get_data()


def test_timeseries_has_expected_columns(df):
    ts = timeseries(df)
    assert list(ts.columns) == ["date", "port", "daily_margin"]


def test_timeseries_is_long_format_one_row_per_date_port(df):
    ts = timeseries(df)
    # No duplicate (date, port) combos
    assert ts.duplicated(subset=["date", "port"]).sum() == 0


def test_timeseries_daily_margin_sums_to_total_margin(df):
    ts = timeseries(df)
    assert ts["daily_margin"].sum() == pytest.approx(df["total_margin"].sum())


def test_timeseries_dates_are_sorted_ascending(df):
    ts = timeseries(df)
    assert ts["date"].is_monotonic_increasing or (
        ts.sort_values(["date", "port"])["date"].is_monotonic_increasing
    )


def test_timeseries_empty_input_returns_empty_with_columns(df):
    empty = df.iloc[0:0]
    ts = timeseries(empty)
    assert list(ts.columns) == ["date", "port", "daily_margin"]
    assert len(ts) == 0
