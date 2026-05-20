from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from bunker_shared.data import get_data, filter_data


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return get_data()


def test_no_filters_returns_full_dataframe(df):
    result = filter_data(df)
    pd.testing.assert_frame_equal(result, df)


def test_date_range_filter_is_inclusive(df):
    result = filter_data(df, date_range=(date(2025, 1, 1), date(2025, 1, 31)))
    assert result["date"].min().date() >= date(2025, 1, 1)
    assert result["date"].max().date() <= date(2025, 1, 31)
    assert len(result) > 0


def test_port_filter_keeps_only_listed_ports(df):
    result = filter_data(df, ports=["Singapore", "Rotterdam"])
    assert set(result["port"].unique()) == {"Singapore", "Rotterdam"}


def test_grade_filter_keeps_only_listed_grades(df):
    result = filter_data(df, grades=["VLSFO"])
    assert set(result["grade"].unique()) == {"VLSFO"}


def test_segment_filter_keeps_only_listed_segments(df):
    result = filter_data(df, segments=["Spot"])
    assert set(result["customer_segment"].unique()) == {"Spot"}


def test_filters_compose(df):
    result = filter_data(
        df,
        date_range=(date(2025, 6, 1), date(2025, 6, 30)),
        ports=["Singapore"],
        grades=["VLSFO", "MGO"],
        segments=["Spot", "Contract"],
    )
    assert (result["port"] == "Singapore").all()
    assert set(result["grade"].unique()).issubset({"VLSFO", "MGO"})
    assert set(result["customer_segment"].unique()).issubset({"Spot", "Contract"})
    assert result["date"].min().date() >= date(2025, 6, 1)
    assert result["date"].max().date() <= date(2025, 6, 30)


def test_empty_list_filter_returns_empty_dataframe(df):
    """An empty list means 'no values selected' — return zero rows."""
    result = filter_data(df, ports=[])
    assert len(result) == 0


def test_none_means_no_filter(df):
    result = filter_data(df, ports=None, grades=None, segments=None, date_range=None)
    pd.testing.assert_frame_equal(result, df)
