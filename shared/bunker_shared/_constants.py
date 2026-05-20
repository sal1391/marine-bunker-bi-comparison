"""Public constants used by every app. Frozen — changing values breaks parity."""
from __future__ import annotations

from datetime import date

PORTS: list[str] = [
    "Singapore", "Rotterdam", "Fujairah", "Houston",
    "Panama", "Gibraltar", "Algeciras", "Hong Kong",
]
GRADES: list[str] = ["VLSFO", "HSFO", "MGO"]
SEGMENTS: list[str] = ["Spot", "Contract", "Reseller"]

SEED: int = 42
N_ROWS: int = 5000

# 24-month window ending on a fixed date so the synthetic data is reproducible
# regardless of when tests are run.
END_DATE: date = date(2026, 5, 1)
START_DATE: date = date(2024, 5, 1)
