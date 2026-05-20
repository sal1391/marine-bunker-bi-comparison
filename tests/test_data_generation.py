from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from bunker_shared import data as data_mod
from bunker_shared._constants import PORTS, GRADES, SEGMENTS, N_ROWS


@pytest.fixture(autouse=True)
def _clear_cache_and_parquet(tmp_path, monkeypatch):
    """Force regeneration on every test so we exercise the generation path."""
    parquet_path = tmp_path / "data.parquet"
    monkeypatch.setattr(data_mod, "PARQUET_PATH", parquet_path)
    data_mod.get_data.cache_clear()
    yield
    data_mod.get_data.cache_clear()


def test_get_data_returns_dataframe_with_expected_columns():
    df = data_mod.get_data()
    assert isinstance(df, pd.DataFrame)
    expected_cols = {
        "date", "port", "grade", "volume_mt",
        "index_price", "sell_price", "cost",
        "customer_segment", "margin_per_mt", "total_margin",
    }
    assert expected_cols.issubset(df.columns)


def test_get_data_has_5000_rows():
    df = data_mod.get_data()
    assert len(df) == N_ROWS


def test_get_data_is_deterministic_across_calls():
    df1 = data_mod.get_data()
    data_mod.get_data.cache_clear()
    df2 = data_mod.get_data()
    pd.testing.assert_frame_equal(df1, df2)


def test_only_known_ports_grades_segments_appear():
    df = data_mod.get_data()
    assert set(df["port"].unique()).issubset(PORTS)
    assert set(df["grade"].unique()).issubset(GRADES)
    assert set(df["customer_segment"].unique()).issubset(SEGMENTS)


def test_margin_per_mt_equals_sell_minus_cost():
    df = data_mod.get_data()
    pd.testing.assert_series_equal(
        df["margin_per_mt"],
        (df["sell_price"] - df["cost"]),
        check_names=False,
    )


def test_total_margin_equals_margin_per_mt_times_volume():
    df = data_mod.get_data()
    pd.testing.assert_series_equal(
        df["total_margin"],
        (df["margin_per_mt"] * df["volume_mt"]),
        check_names=False,
    )


def test_volume_within_plausible_range():
    df = data_mod.get_data()
    assert (df["volume_mt"] >= 50).all()
    assert (df["volume_mt"] <= 5000).all()


def test_parquet_is_written_on_first_call(tmp_path):
    # Re-point parquet to a known empty path
    target = tmp_path / "sub" / "data.parquet"
    target.parent.mkdir()
    data_mod.PARQUET_PATH = target
    data_mod.get_data.cache_clear()

    assert not target.exists()
    data_mod.get_data()
    assert target.exists()
    assert target.stat().st_size > 1000  # parquet has real content


def test_parquet_is_read_on_second_call_without_regenerating(monkeypatch, tmp_path):
    target = tmp_path / "data.parquet"
    monkeypatch.setattr(data_mod, "PARQUET_PATH", target)
    data_mod.get_data.cache_clear()

    # First call writes parquet
    df_first = data_mod.get_data()
    data_mod.get_data.cache_clear()

    # Make _generate raise — proves second call reads parquet, doesn't generate
    monkeypatch.setattr(
        data_mod, "_generate",
        lambda: (_ for _ in ()).throw(AssertionError("must not regenerate")),
    )
    df_second = data_mod.get_data()
    pd.testing.assert_frame_equal(df_first, df_second)
