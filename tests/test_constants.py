from bunker_shared._constants import (
    PORTS, GRADES, SEGMENTS, SEED, N_ROWS, START_DATE, END_DATE,
)


def test_ports_are_eight_known_bunker_hubs():
    assert PORTS == [
        "Singapore", "Rotterdam", "Fujairah", "Houston",
        "Panama", "Gibraltar", "Algeciras", "Hong Kong",
    ]


def test_grades_are_three():
    assert GRADES == ["VLSFO", "HSFO", "MGO"]


def test_segments_are_three():
    assert SEGMENTS == ["Spot", "Contract", "Reseller"]


def test_seed_is_fixed_at_42():
    assert SEED == 42


def test_row_count_is_5000():
    assert N_ROWS == 5000


def test_date_range_is_24_months():
    delta_days = (END_DATE - START_DATE).days
    assert 729 <= delta_days <= 732   # 24 months ± leap/end-of-month
