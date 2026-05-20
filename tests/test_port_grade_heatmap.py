from __future__ import annotations

import pandas as pd
import pytest

from bunker_shared.data import get_data, port_grade_heatmap
from bunker_shared._constants import PORTS, GRADES


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return get_data()


def test_rows_are_eight_ports(df):
    pivot = port_grade_heatmap(df)
    assert list(pivot.index) == PORTS


def test_columns_are_three_grades(df):
    pivot = port_grade_heatmap(df)
    assert list(pivot.columns) == GRADES


def test_cell_is_avg_margin_per_mt(df):
    pivot = port_grade_heatmap(df)
    sgp_vlsfo_expected = df[
        (df["port"] == "Singapore") & (df["grade"] == "VLSFO")
    ]["margin_per_mt"].mean()
    assert pivot.loc["Singapore", "VLSFO"] == pytest.approx(sgp_vlsfo_expected)


def test_empty_input_returns_zero_heatmap(df):
    empty = df.iloc[0:0]
    pivot = port_grade_heatmap(empty)
    assert list(pivot.index) == PORTS
    assert list(pivot.columns) == GRADES
    assert pivot.values.sum() == 0.0
