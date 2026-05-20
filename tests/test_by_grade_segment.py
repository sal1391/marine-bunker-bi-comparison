from __future__ import annotations

import pandas as pd
import pytest

from bunker_shared.data import get_data, by_grade_segment
from bunker_shared._constants import GRADES, SEGMENTS


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return get_data()


def test_index_is_three_grades(df):
    pivot = by_grade_segment(df)
    assert list(pivot.index) == GRADES


def test_columns_are_three_segments(df):
    pivot = by_grade_segment(df)
    assert list(pivot.columns) == SEGMENTS


def test_values_sum_to_total_margin(df):
    pivot = by_grade_segment(df)
    assert pivot.values.sum() == pytest.approx(df["total_margin"].sum())


def test_empty_input_returns_zero_pivot(df):
    empty = df.iloc[0:0]
    pivot = by_grade_segment(empty)
    assert list(pivot.index) == GRADES
    assert list(pivot.columns) == SEGMENTS
    assert pivot.values.sum() == 0.0
