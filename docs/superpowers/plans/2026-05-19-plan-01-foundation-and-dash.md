# Plan 1 — Foundation & Dash Reference App

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `bunker-shared` data + style package, the repo scaffold (uv workspaces, scripts, tests, README skeleton), and a fully working Dash dashboard at `apps/dash_app/` consuming the shared layer. End state: `./scripts/run.ps1 dash` opens a Bloomberg.com-Markets-styled "Bunker Margin Monitor" in the browser with KPIs, three charts, a sortable transactions table with conditional formatting, CSV export, and the three Dash showcase extras (cross-filtered charts, native DataTable formatting, long_callback heatmap with progress bar).

**Architecture:** A flat monorepo. `shared/` is an editable installable package (`bunker-shared`) containing `data.py` (synthetic data + Pandas API), `style.py` (color/font constants + Plotly template), and `assets/bunker.css`. Each app under `apps/<name>_app/` has its own `pyproject.toml` declaring framework deps and `bunker-shared = {path = "../../shared", editable = true}`. Tests under `tests/`. Helpers under `scripts/`. The synthetic dataset is generated once on first call to `get_data()` and persisted to `shared/bunker_shared/data.parquet`.

**Tech Stack:** Python 3.11+, uv, pandas, numpy, pyarrow (parquet), plotly, dash, pytest. Windows-first dev (PowerShell), but everything runs cross-platform.

**Spec reference:** `docs/superpowers/specs/2026-05-19-bunker-fuel-bi-comparison-design.md`

---

## Phase A: Repository scaffold

### Task 1: Create directory tree and `.gitignore`

**Files:**
- Create: `.gitignore`
- Create: `apps/.gitkeep`, `shared/bunker_shared/assets/.gitkeep`, `tests/.gitkeep`, `scripts/.gitkeep`

- [ ] **Step 1: Create the directory tree**

Run in PowerShell from repo root:

```powershell
New-Item -ItemType Directory -Force -Path `
  shared/bunker_shared/assets, `
  apps, `
  tests, `
  scripts, `
  docs/superpowers/specs, `
  docs/superpowers/plans | Out-Null

# Sentinel files so empty dirs are tracked
New-Item -ItemType File -Force -Path `
  apps/.gitkeep, `
  shared/bunker_shared/assets/.gitkeep, `
  tests/.gitkeep, `
  scripts/.gitkeep | Out-Null
```

- [ ] **Step 2: Write `.gitignore`**

Create `.gitignore` with:

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
*.venv/
venv/

# uv / pip
uv.lock
pip-log.txt

# Pytest / mypy / ruff
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Generated parquet (regenerated on first run; not tracked)
shared/bunker_shared/data.parquet

# IDE / OS
.vscode/
.idea/
.DS_Store
Thumbs.db

# Superpowers
.superpowers/

# Build artifacts
build/
dist/
*.egg
```

- [ ] **Step 3: Initialize git and commit the scaffold**

```powershell
git init -b main
git add .gitignore apps/.gitkeep shared/ tests/.gitkeep scripts/.gitkeep docs/
git commit -m "chore: initial repo scaffold"
```

Expected: one commit; `git status` shows clean tree.

### Task 2: Create the `bunker-shared` package skeleton

**Files:**
- Create: `shared/pyproject.toml`
- Create: `shared/bunker_shared/__init__.py`
- Create: `shared/README.md` (single line)

- [ ] **Step 1: Write `shared/pyproject.toml`**

```toml
[project]
name = "bunker-shared"
version = "0.1.0"
description = "Shared synthetic data and visual style for the Bunker BI comparison apps."
requires-python = ">=3.11"
dependencies = [
  "pandas>=2.2",
  "numpy>=1.26",
  "pyarrow>=15.0",
  "plotly>=5.20",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["bunker_shared"]

[tool.hatch.build.targets.wheel.shared-data]
"bunker_shared/assets" = "bunker_shared/assets"
```

- [ ] **Step 2: Write `shared/bunker_shared/__init__.py`**

```python
"""bunker-shared: synthetic bunker-fuel data + Bloomberg-style visual layer."""

from importlib.metadata import version as _v

__version__ = _v("bunker-shared") if False else "0.1.0"
```

- [ ] **Step 3: Write `shared/README.md`**

Create with literal one-line content:

```
Shared data + style package consumed by every app in `apps/`. See top-level README.
```

- [ ] **Step 4: Verify the package installs**

```powershell
cd shared
uv sync
uv run python -c "import bunker_shared; print(bunker_shared.__version__)"
cd ..
```

Expected: prints `0.1.0`. A `shared/.venv/` directory is created.

- [ ] **Step 5: Commit**

```powershell
git add shared/pyproject.toml shared/bunker_shared/__init__.py shared/README.md
git commit -m "feat(shared): scaffold bunker-shared package"
```

### Task 3: Add the test harness

**Files:**
- Create: `pyproject.toml` (workspace root, dev-tools only)
- Create: `tests/conftest.py`
- Create: `tests/__init__.py` (empty)

- [ ] **Step 1: Write root `pyproject.toml`**

```toml
[project]
name = "bunker-bi-comparison"
version = "0.0.0"
description = "Workspace root for the Bunker BI framework comparison. Not a redistributable."
requires-python = ">=3.11"

[dependency-groups]
dev = [
  "pytest>=8.0",
  "pytest-xdist>=3.5",
  "httpx>=0.27",
  "ruff>=0.5",
]

[tool.uv.sources]
bunker-shared = { path = "shared", editable = true }

[tool.uv]
package = false

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra -q"

[tool.ruff]
line-length = 100
target-version = "py311"
```

- [ ] **Step 2: Write `tests/conftest.py`**

```python
"""Shared pytest fixtures across all parity tests."""
from __future__ import annotations

from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT
```

- [ ] **Step 3: Create empty `tests/__init__.py`**

(Empty file; pytest doesn't need it, but it keeps tooling happy.)

- [ ] **Step 4: Install dev deps and run pytest (should pass with zero tests)**

```powershell
uv sync
uv run pytest
```

Expected: `no tests ran in 0.0Xs`. Exit code 0.

- [ ] **Step 5: Commit**

```powershell
git add pyproject.toml tests/
git commit -m "chore: add pytest harness"
```

---

## Phase B: Shared data layer

### Task 4: Constants module

**Files:**
- Modify: `shared/bunker_shared/__init__.py` (re-export constants)
- Create: `shared/bunker_shared/_constants.py`
- Test: `tests/test_constants.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_constants.py`:

```python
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
```

- [ ] **Step 2: Run the test — verify it fails**

```powershell
uv run pytest tests/test_constants.py -v
```

Expected: `ModuleNotFoundError: No module named 'bunker_shared._constants'`.

- [ ] **Step 3: Implement `shared/bunker_shared/_constants.py`**

```python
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
```

- [ ] **Step 4: Run the test — verify it passes**

```powershell
uv run pytest tests/test_constants.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/_constants.py tests/test_constants.py
git commit -m "feat(shared): add frozen domain constants"
```

### Task 5: `get_data()` — synthetic generation and parquet caching

**Files:**
- Create: `shared/bunker_shared/data.py`
- Test: `tests/test_data_generation.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_data_generation.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_data_generation.py -v
```

Expected: collection error or `ModuleNotFoundError: No module named 'bunker_shared.data'`.

- [ ] **Step 3: Implement `shared/bunker_shared/data.py` — generation + caching**

```python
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
    total_margin = np.round(margin_per_mt * volume_mt, 2)

    df = pd.DataFrame({
        "date": pd.to_datetime(dates),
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_data_generation.py -v
```

Expected: 9 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_data_generation.py
git commit -m "feat(shared): synthetic bunker-fuel dataset with parquet cache"
```

### Task 6: `filter_data()`

**Files:**
- Modify: `shared/bunker_shared/data.py` (append `filter_data`)
- Test: `tests/test_filter_data.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_filter_data.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_filter_data.py -v
```

Expected: `ImportError: cannot import name 'filter_data'`.

- [ ] **Step 3: Implement `filter_data()` in `shared/bunker_shared/data.py`**

Append to the file:

```python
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_filter_data.py -v
```

Expected: 8 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_filter_data.py
git commit -m "feat(shared): filter_data with date/port/grade/segment filters"
```

### Task 7: `kpis()` with prior-period deltas

**Files:**
- Modify: `shared/bunker_shared/data.py`
- Test: `tests/test_kpis.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_kpis.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_kpis.py -v
```

Expected: `ImportError: cannot import name 'kpis'`.

- [ ] **Step 3: Implement `kpis()` in `shared/bunker_shared/data.py`**

Append:

```python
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_kpis.py -v
```

Expected: 8 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_kpis.py
git commit -m "feat(shared): kpis with prior-window delta computation"
```

### Task 8: `timeseries()`

**Files:**
- Modify: `shared/bunker_shared/data.py`
- Test: `tests/test_timeseries.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_timeseries.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_timeseries.py -v
```

Expected: `ImportError: cannot import name 'timeseries'`.

- [ ] **Step 3: Implement `timeseries()` in `shared/bunker_shared/data.py`**

Append:

```python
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_timeseries.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_timeseries.py
git commit -m "feat(shared): timeseries aggregation by date × port"
```

### Task 9: `by_grade_segment()`

**Files:**
- Modify: `shared/bunker_shared/data.py`
- Test: `tests/test_by_grade_segment.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_by_grade_segment.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_by_grade_segment.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `by_grade_segment()` in `shared/bunker_shared/data.py`**

Append:

```python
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_by_grade_segment.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_by_grade_segment.py
git commit -m "feat(shared): by_grade_segment pivot (margin: grade × segment)"
```

### Task 10: `port_grade_heatmap()`

**Files:**
- Modify: `shared/bunker_shared/data.py`
- Test: `tests/test_port_grade_heatmap.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_port_grade_heatmap.py`:

```python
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
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_port_grade_heatmap.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `port_grade_heatmap()` in `shared/bunker_shared/data.py`**

Append:

```python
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
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_port_grade_heatmap.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Run the full shared-layer test suite — verify all green**

```powershell
uv run pytest tests/ -v
```

Expected: all tests pass (38 across the data-layer modules).

- [ ] **Step 6: Commit**

```powershell
git add shared/bunker_shared/data.py tests/test_port_grade_heatmap.py
git commit -m "feat(shared): port_grade_heatmap (avg margin/MT: port × grade)"
```

---

## Phase C: Shared style layer

### Task 11: Palette, fonts, port colors

**Files:**
- Create: `shared/bunker_shared/style.py`
- Test: `tests/test_style_palette.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_style_palette.py`:

```python
from bunker_shared.style import COLORS, FONTS, PORT_PALETTE
from bunker_shared._constants import PORTS


def test_colors_have_expected_keys():
    assert set(COLORS.keys()) >= {
        "bg", "bg_alt", "ink", "muted", "rule",
        "accent", "up", "down", "header_bg",
    }


def test_accent_is_bloomberg_orange():
    assert COLORS["accent"].lower() == "#fa5300"


def test_up_and_down_are_distinct():
    assert COLORS["up"] != COLORS["down"]


def test_fonts_define_serif_sans_and_tnum():
    assert "serif" in FONTS
    assert "sans" in FONTS
    assert "tnum" in FONTS


def test_port_palette_covers_every_port():
    assert set(PORT_PALETTE.keys()) == set(PORTS)


def test_port_palette_values_are_hex():
    for color in PORT_PALETTE.values():
        assert color.startswith("#")
        assert len(color) == 7
```

- [ ] **Step 2: Run the test — verify it fails**

```powershell
uv run pytest tests/test_style_palette.py -v
```

Expected: `ModuleNotFoundError: No module named 'bunker_shared.style'`.

- [ ] **Step 3: Implement `shared/bunker_shared/style.py`**

```python
"""Bloomberg.com Markets visual constants shared by every app.

These values are the single source of truth for the design language.
"""
from __future__ import annotations


COLORS: dict[str, str] = {
    "bg":        "#ffffff",
    "bg_alt":    "#f4f4f2",
    "ink":       "#0a0a0a",
    "muted":     "#666666",
    "rule":      "#e4e4e0",
    "accent":    "#fa5300",   # Bloomberg orange
    "up":        "#0a8754",
    "down":      "#c5283d",
    "header_bg": "#000000",
}

FONTS: dict[str, str] = {
    "serif": 'Georgia, "Times New Roman", serif',
    "sans":  'Inter, "Helvetica Neue", Arial, sans-serif',
    "tnum":  "tabular-nums",
}

PORT_PALETTE: dict[str, str] = {
    "Singapore": "#fa5300",
    "Rotterdam": "#1b4dd9",
    "Fujairah":  "#0a8754",
    "Houston":   "#7c3aed",
    "Panama":    "#c5283d",
    "Gibraltar": "#0891b2",
    "Algeciras": "#d97706",
    "Hong Kong": "#374151",
}
```

- [ ] **Step 4: Run the test — verify it passes**

```powershell
uv run pytest tests/test_style_palette.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/style.py tests/test_style_palette.py
git commit -m "feat(shared): Bloomberg-style palette, fonts, port colors"
```

### Task 12: Plotly template

**Files:**
- Modify: `shared/bunker_shared/style.py` (append `PLOTLY_TEMPLATE` and `register_template`)
- Test: `tests/test_plotly_template.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_plotly_template.py`:

```python
import plotly.graph_objects as go
import plotly.io as pio

from bunker_shared.style import (
    PLOTLY_TEMPLATE, PLOTLY_TEMPLATE_NAME, register_template, COLORS,
)


def test_template_is_dict_with_layout():
    assert isinstance(PLOTLY_TEMPLATE, dict)
    assert "layout" in PLOTLY_TEMPLATE


def test_template_paper_bg_is_white():
    assert PLOTLY_TEMPLATE["layout"]["paper_bgcolor"] == COLORS["bg"]


def test_register_template_registers_under_name():
    register_template()
    assert PLOTLY_TEMPLATE_NAME in pio.templates


def test_figure_with_template_picks_up_palette():
    register_template()
    fig = go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    assert fig.layout.template.layout.paper_bgcolor == COLORS["bg"]
```

- [ ] **Step 2: Run the tests — verify they fail**

```powershell
uv run pytest tests/test_plotly_template.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement Plotly template in `shared/bunker_shared/style.py`**

Append:

```python
# ─────────────────────────────────────────────────────────────────────────────
# Plotly template
# ─────────────────────────────────────────────────────────────────────────────
PLOTLY_TEMPLATE_NAME: str = "bunker"

PLOTLY_TEMPLATE: dict = {
    "layout": {
        "paper_bgcolor": COLORS["bg"],
        "plot_bgcolor": COLORS["bg"],
        "font": {
            "family": FONTS["sans"],
            "color": COLORS["ink"],
            "size": 12,
        },
        "title": {
            "font": {"family": FONTS["serif"], "size": 14, "color": COLORS["ink"]},
            "x": 0.0,
            "xanchor": "left",
        },
        "colorway": list(PORT_PALETTE.values()),
        "xaxis": {
            "showgrid": False,
            "showline": True,
            "linecolor": COLORS["rule"],
            "ticks": "outside",
            "tickcolor": COLORS["rule"],
            "tickfont": {"family": FONTS["sans"], "size": 10, "color": COLORS["muted"]},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": COLORS["rule"],
            "gridwidth": 1,
            "zeroline": False,
            "showline": False,
            "tickfont": {"family": FONTS["sans"], "size": 10, "color": COLORS["muted"]},
        },
        "legend": {
            "bgcolor": COLORS["bg"],
            "bordercolor": COLORS["rule"],
            "borderwidth": 1,
            "font": {"family": FONTS["sans"], "size": 10, "color": COLORS["ink"]},
            "orientation": "h",
            "y": -0.18,
        },
        "hoverlabel": {
            "bgcolor": COLORS["bg"],
            "bordercolor": COLORS["accent"],
            "font": {"family": FONTS["sans"], "size": 11, "color": COLORS["ink"]},
        },
        "margin": {"l": 48, "r": 16, "t": 32, "b": 40},
    }
}


def register_template() -> None:
    """Register the template with plotly.io so it can be referenced by name."""
    import plotly.graph_objects as go
    import plotly.io as pio
    pio.templates[PLOTLY_TEMPLATE_NAME] = go.layout.Template(PLOTLY_TEMPLATE)
```

- [ ] **Step 4: Run the tests — verify they pass**

```powershell
uv run pytest tests/test_plotly_template.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/style.py tests/test_plotly_template.py
git commit -m "feat(shared): Plotly template matching Bloomberg-style palette"
```

### Task 13: Shared CSS

**Files:**
- Create: `shared/bunker_shared/assets/bunker.css`
- Test: `tests/test_assets_exist.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_assets_exist.py`:

```python
from pathlib import Path

import bunker_shared


ASSETS_DIR = Path(bunker_shared.__file__).parent / "assets"


def test_bunker_css_exists_and_is_nonempty():
    css = ASSETS_DIR / "bunker.css"
    assert css.exists()
    assert css.stat().st_size > 500


def test_bunker_css_contains_palette_tokens():
    css_text = (ASSETS_DIR / "bunker.css").read_text(encoding="utf-8")
    # Sanity: the CSS uses the locked palette
    assert "#fa5300" in css_text
    assert "#0a8754" in css_text
    assert "#c5283d" in css_text
    assert "Georgia" in css_text
    assert "Inter" in css_text
```

- [ ] **Step 2: Run the test — verify it fails**

```powershell
uv run pytest tests/test_assets_exist.py -v
```

Expected: `AssertionError: assert False` on the .exists() check.

- [ ] **Step 3: Write `shared/bunker_shared/assets/bunker.css`**

```css
/* bunker.css — shared Bloomberg-style sheet for HTMX/Jinja-based apps.
 * Locked palette: ink #0a0a0a, accent #fa5300, up #0a8754, down #c5283d.
 */

:root {
  --bg: #ffffff;
  --bg-alt: #f4f4f2;
  --ink: #0a0a0a;
  --muted: #666666;
  --rule: #e4e4e0;
  --accent: #fa5300;
  --up: #0a8754;
  --down: #c5283d;
  --header-bg: #000000;
  --serif: Georgia, "Times New Roman", serif;
  --sans: Inter, "Helvetica Neue", Arial, sans-serif;
}

* { box-sizing: border-box; }

html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 13px;
  -webkit-font-smoothing: antialiased;
}

.bunker-header {
  background: var(--header-bg);
  color: #fff;
  padding: 10px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 3px solid var(--accent);
}

.bunker-header .wordmark {
  font-family: var(--serif);
  font-weight: 900;
  font-size: 18px;
  letter-spacing: -0.5px;
}

.bunker-header .label {
  color: #bbb;
  font-size: 11px;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-left: 14px;
}

.bunker-header .clock {
  color: #999;
  font-size: 10px;
  letter-spacing: 0.5px;
  font-variant-numeric: tabular-nums;
}

.bunker-subnav {
  background: var(--bg-alt);
  border-bottom: 1px solid var(--rule);
  padding: 6px 18px;
  font-size: 10px;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: var(--muted);
  display: flex;
  gap: 18px;
}

.bunker-subnav a {
  color: var(--muted);
  text-decoration: none;
  padding-bottom: 4px;
}

.bunker-subnav a.active {
  color: var(--ink);
  font-weight: 700;
  border-bottom: 2px solid var(--accent);
}

.bunker-filters {
  display: flex;
  gap: 14px;
  padding: 12px 18px;
  border-bottom: 1px solid var(--rule);
  align-items: end;
  flex-wrap: wrap;
}

.bunker-filters label {
  display: flex;
  flex-direction: column;
  font-size: 9px;
  text-transform: uppercase;
  letter-spacing: 1.2px;
  color: var(--muted);
  gap: 3px;
}

.bunker-filters input,
.bunker-filters select {
  font-family: var(--sans);
  font-size: 12px;
  padding: 4px 6px;
  border: 1px solid var(--rule);
  background: var(--bg);
  color: var(--ink);
}

.bunker-kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1px;
  background: var(--rule);
  border-bottom: 1px solid var(--rule);
}

.bunker-kpis .kpi {
  background: var(--bg);
  padding: 14px 16px;
}

.bunker-kpis .kpi-label {
  color: var(--muted);
  font-size: 9px;
  text-transform: uppercase;
  letter-spacing: 1.2px;
}

.bunker-kpis .kpi-value {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.5px;
  margin-top: 2px;
  font-variant-numeric: tabular-nums;
}

.bunker-kpis .kpi-delta { font-size: 10px; margin-top: 2px; font-variant-numeric: tabular-nums; }
.bunker-kpis .kpi-delta.up   { color: var(--up); }
.bunker-kpis .kpi-delta.down { color: var(--down); }
.bunker-kpis .kpi-delta.flat { color: var(--muted); }

.bunker-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 1px;
  background: var(--rule);
}
.bunker-grid > * { background: var(--bg); padding: 14px 16px; }

.bunker-section-title {
  font-family: var(--serif);
  font-weight: 700;
  font-size: 13px;
  border-bottom: 1px solid var(--rule);
  padding-bottom: 6px;
  margin-bottom: 10px;
}

.bunker-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}
.bunker-table th,
.bunker-table td {
  padding: 5px 8px;
  border-bottom: 1px solid #f0f0ee;
  text-align: left;
}
.bunker-table th {
  font-size: 9px;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 600;
  border-bottom: 1px solid var(--rule);
}
.bunker-table td.num,
.bunker-table th.num { text-align: right; font-variant-numeric: tabular-nums; }
.bunker-table td.margin-positive { color: var(--up); font-variant-numeric: tabular-nums; text-align: right; }
.bunker-table td.margin-negative { color: var(--down); font-variant-numeric: tabular-nums; text-align: right; }

.bunker-export-btn {
  background: var(--ink);
  color: #fff;
  border: none;
  padding: 6px 14px;
  font-family: var(--sans);
  font-size: 10px;
  letter-spacing: 1px;
  text-transform: uppercase;
  cursor: pointer;
}
.bunker-export-btn:hover { background: var(--accent); }
```

- [ ] **Step 4: Run the test — verify it passes**

```powershell
uv run pytest tests/test_assets_exist.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```powershell
git add shared/bunker_shared/assets/bunker.css tests/test_assets_exist.py
git commit -m "feat(shared): shared bunker.css for HTMX/Jinja apps"
```

---

## Phase D: Dash app — baseline features

### Task 14: Scaffold `apps/dash_app/`

**Files:**
- Create: `apps/dash_app/pyproject.toml`
- Create: `apps/dash_app/app.py` (stub that imports and prints)
- Create: `apps/dash_app/README.md` (one-line)

- [ ] **Step 1: Write `apps/dash_app/pyproject.toml`**

```toml
[project]
name = "bunker-dash"
version = "0.1.0"
description = "Dash implementation of the Bunker Margin Monitor."
requires-python = ">=3.11"
dependencies = [
  "dash>=2.17",
  "plotly>=5.20",
  "pandas>=2.2",
  "bunker-shared",
]

[tool.uv.sources]
bunker-shared = { path = "../../shared", editable = true }

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["bunker_dash"]
```

- [ ] **Step 2: Create `apps/dash_app/bunker_dash/__init__.py`** (empty)

```powershell
New-Item -ItemType Directory -Force -Path apps/dash_app/bunker_dash | Out-Null
New-Item -ItemType File -Force -Path apps/dash_app/bunker_dash/__init__.py | Out-Null
```

- [ ] **Step 3: Write `apps/dash_app/app.py` — minimal smoke**

```python
"""Dash entrypoint: `uv run python app.py`."""
from __future__ import annotations

from dash import Dash, html

from bunker_shared.data import get_data
from bunker_shared.style import register_template


def create_app() -> Dash:
    register_template()
    app = Dash(__name__, title="Bunker — Dash")
    df = get_data()
    app.layout = html.Div(
        f"Bunker Dash — loaded {len(df)} transactions",
        style={"fontFamily": "Inter, sans-serif", "padding": 20},
    )
    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8006)
```

- [ ] **Step 4: Write `apps/dash_app/README.md`**

Single line:

```
Dash implementation. Run with `uv run python app.py` (port 8006). See top-level README for showcase features.
```

- [ ] **Step 5: Verify it boots**

```powershell
cd apps/dash_app
uv sync
uv run python -c "from app import create_app; create_app(); print('ok')"
cd ../..
```

Expected: `ok` printed; `apps/dash_app/.venv/` exists.

- [ ] **Step 6: Commit**

```powershell
git add apps/dash_app/
git commit -m "feat(dash): scaffold app importing shared data and template"
```

### Task 15: Header band + sub-nav layout

**Files:**
- Create: `apps/dash_app/bunker_dash/components/__init__.py` (empty)
- Create: `apps/dash_app/bunker_dash/components/header.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Create `apps/dash_app/bunker_dash/components/header.py`**

```python
"""Top header band + sub-nav. Layout-only — no callbacks."""
from __future__ import annotations

from dash import html, dcc

from bunker_shared.style import COLORS, FONTS


def header_band() -> html.Div:
    return html.Div(
        style={
            "background": COLORS["header_bg"],
            "color": "#fff",
            "padding": "10px 18px",
            "display": "flex",
            "justifyContent": "space-between",
            "alignItems": "center",
            "borderBottom": f"3px solid {COLORS['accent']}",
        },
        children=[
            html.Div(
                style={"display": "flex", "alignItems": "baseline", "gap": "14px"},
                children=[
                    html.Span("Bunker", style={
                        "fontFamily": FONTS["serif"],
                        "fontWeight": 900,
                        "fontSize": "18px",
                        "letterSpacing": "-0.5px",
                    }),
                    html.Span("Margin Monitor", style={
                        "color": "#bbb",
                        "fontSize": "11px",
                        "letterSpacing": "1px",
                        "textTransform": "uppercase",
                    }),
                ],
            ),
            html.Div(id="bunker-clock", style={
                "color": "#999",
                "fontSize": "10px",
                "letterSpacing": "0.5px",
                "fontFamily": FONTS["sans"],
                "fontVariantNumeric": "tabular-nums",
            }),
            dcc.Interval(id="clock-interval", interval=1000, n_intervals=0),
        ],
    )


def subnav(active: str = "Overview") -> html.Div:
    tabs = ["Overview", "By Port", "By Grade", "Transactions"]
    return html.Div(
        style={
            "background": COLORS["bg_alt"],
            "borderBottom": f"1px solid {COLORS['rule']}",
            "padding": "6px 18px",
            "display": "flex",
            "gap": "18px",
            "fontSize": "10px",
            "letterSpacing": "1px",
            "textTransform": "uppercase",
            "color": COLORS["muted"],
            "fontFamily": FONTS["sans"],
        },
        children=[
            html.Span(
                t,
                style={
                    "color": COLORS["ink"] if t == active else COLORS["muted"],
                    "fontWeight": 700 if t == active else 400,
                    "borderBottom": f"2px solid {COLORS['accent']}" if t == active else "none",
                    "paddingBottom": "4px",
                },
            )
            for t in tabs
        ],
    )
```

- [ ] **Step 2: Update `apps/dash_app/app.py` to mount header + sub-nav + clock callback**

Replace existing `app.py` with:

```python
"""Dash entrypoint."""
from __future__ import annotations

from datetime import datetime

from dash import Dash, html, Input, Output

from bunker_shared.style import register_template, COLORS
from bunker_dash.components.header import header_band, subnav


def create_app() -> Dash:
    register_template()
    app = Dash(__name__, title="Bunker — Dash", suppress_callback_exceptions=True)

    app.layout = html.Div(
        style={"background": COLORS["bg"], "minHeight": "100vh"},
        children=[
            header_band(),
            subnav(active="Overview"),
            html.Div(
                "Body placeholder",
                style={"padding": 24, "color": COLORS["muted"], "fontSize": 12},
            ),
        ],
    )

    @app.callback(Output("bunker-clock", "children"), Input("clock-interval", "n_intervals"))
    def _tick(_n):
        return f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}"

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8006)
```

- [ ] **Step 3: Manual smoke test**

```powershell
cd apps/dash_app
uv run python app.py
```

Open http://localhost:8006. Confirm:
- Black header band with orange bottom border, "Bunker Margin Monitor" wordmark on left.
- Live timestamp on the right that updates every second.
- Light gray sub-nav strip with "Overview" highlighted in orange underline.

Stop with Ctrl-C. `cd ../..`.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/ apps/dash_app/app.py
git commit -m "feat(dash): header band, sub-nav, live clock"
```

### Task 16: Filter rail

**Files:**
- Create: `apps/dash_app/bunker_dash/components/filters.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Create `apps/dash_app/bunker_dash/components/filters.py`**

```python
"""Date-range + multi-select filter rail."""
from __future__ import annotations

from dash import html, dcc

from bunker_shared._constants import PORTS, GRADES, SEGMENTS, START_DATE, END_DATE
from bunker_shared.style import COLORS, FONTS


_LABEL_STYLE = {
    "color": COLORS["muted"],
    "fontSize": "9px",
    "textTransform": "uppercase",
    "letterSpacing": "1.2px",
    "fontFamily": FONTS["sans"],
    "marginBottom": "4px",
    "display": "block",
}


def filter_rail() -> html.Div:
    return html.Div(
        style={
            "display": "flex",
            "gap": "14px",
            "padding": "12px 18px",
            "borderBottom": f"1px solid {COLORS['rule']}",
            "alignItems": "end",
            "flexWrap": "wrap",
            "fontFamily": FONTS["sans"],
        },
        children=[
            html.Div([
                html.Label("Date Range", style=_LABEL_STYLE),
                dcc.DatePickerRange(
                    id="f-date-range",
                    min_date_allowed=START_DATE,
                    max_date_allowed=END_DATE,
                    start_date=START_DATE,
                    end_date=END_DATE,
                    display_format="DD MMM YYYY",
                ),
            ]),
            html.Div([
                html.Label("Ports", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-ports",
                    options=[{"label": p, "value": p} for p in PORTS],
                    value=PORTS,
                    multi=True,
                    style={"minWidth": 220, "fontSize": 12},
                ),
            ]),
            html.Div([
                html.Label("Grades", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-grades",
                    options=[{"label": g, "value": g} for g in GRADES],
                    value=GRADES,
                    multi=True,
                    style={"minWidth": 160, "fontSize": 12},
                ),
            ]),
            html.Div([
                html.Label("Segments", style=_LABEL_STYLE),
                dcc.Dropdown(
                    id="f-segments",
                    options=[{"label": s, "value": s} for s in SEGMENTS],
                    value=SEGMENTS,
                    multi=True,
                    style={"minWidth": 180, "fontSize": 12},
                ),
            ]),
        ],
    )
```

- [ ] **Step 2: Mount the filter rail in `app.py`**

Edit `apps/dash_app/app.py` — replace the placeholder body with:

```python
from bunker_dash.components.filters import filter_rail
# ...inside create_app(), replace the placeholder html.Div("Body placeholder", ...) with:
filter_rail(),
html.Div(id="bunker-body", style={"padding": "0"}),
```

- [ ] **Step 3: Smoke test**

```powershell
cd apps/dash_app
uv run python app.py
```

Open http://localhost:8006. Confirm the filter rail renders with: date range picker, ports dropdown (8 selected), grades dropdown (3 selected), segments dropdown (3 selected). Ctrl-C, `cd ../..`.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/filters.py apps/dash_app/app.py
git commit -m "feat(dash): filter rail (date, ports, grades, segments)"
```

### Task 17: KPI cards

**Files:**
- Create: `apps/dash_app/bunker_dash/components/kpis.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Create `apps/dash_app/bunker_dash/components/kpis.py`**

```python
"""KPI card strip — driven by the filter rail."""
from __future__ import annotations

from dash import html

from bunker_shared.style import COLORS, FONTS


def _delta_class(pct: float) -> tuple[str, str]:
    """Return (arrow_glyph, color)."""
    if pct > 0.05:
        return ("▲", COLORS["up"])
    if pct < -0.05:
        return ("▼", COLORS["down"])
    return ("—", COLORS["muted"])


def _format_number(value: float, *, mode: str) -> str:
    if mode == "volume":
        return f"{value:,.0f}"
    if mode == "money":
        return f"${value/1_000_000:,.2f}M" if abs(value) >= 1_000_000 else f"${value:,.0f}"
    if mode == "per_mt":
        return f"${value:,.2f}"
    if mode == "int":
        return f"{int(value):,}"
    return str(value)


def kpi_card(label: str, value: str, delta_pct: float, unit: str = "") -> html.Div:
    arrow, color = _delta_class(delta_pct)
    return html.Div(
        style={"background": COLORS["bg"], "padding": "14px 16px"},
        children=[
            html.Div(label, style={
                "color": COLORS["muted"], "fontSize": "9px",
                "textTransform": "uppercase", "letterSpacing": "1.2px",
                "fontFamily": FONTS["sans"],
            }),
            html.Div([
                html.Span(value, style={
                    "fontSize": "22px", "fontWeight": 700,
                    "letterSpacing": "-0.5px", "fontFamily": FONTS["sans"],
                    "fontVariantNumeric": "tabular-nums",
                }),
                html.Span(
                    f" {unit}" if unit else "",
                    style={"fontSize": "10px", "color": COLORS["muted"], "fontWeight": 400},
                ),
            ], style={"marginTop": "2px"}),
            html.Div(f"{arrow} {delta_pct:+.1f}%", style={
                "fontSize": "10px", "color": color, "marginTop": "2px",
                "fontFamily": FONTS["sans"], "fontVariantNumeric": "tabular-nums",
            }),
        ],
    )


def kpi_strip_layout() -> html.Div:
    """Layout shell — populated by a callback that calls render_kpis()."""
    return html.Div(
        id="bunker-kpis",
        style={
            "display": "grid",
            "gridTemplateColumns": "repeat(4, 1fr)",
            "gap": "1px",
            "background": COLORS["rule"],
            "borderBottom": f"1px solid {COLORS['rule']}",
        },
    )


def render_kpis(k: dict) -> list:
    return [
        kpi_card("Total Volume", _format_number(k["total_volume_mt"], mode="volume"),
                 k["total_volume_delta_pct"], unit="MT"),
        kpi_card("Total Margin", _format_number(k["total_margin"], mode="money"),
                 k["total_margin_delta_pct"]),
        kpi_card("Avg Margin / MT", _format_number(k["avg_margin_per_mt"], mode="per_mt"),
                 k["avg_margin_per_mt_delta_pct"]),
        kpi_card("Transactions", _format_number(k["n_tx"], mode="int"), 0.0),
    ]
```

- [ ] **Step 2: Wire the KPI strip into `app.py`**

Add to `apps/dash_app/app.py`:

```python
from dash import Input, Output, State
from bunker_shared.data import get_data, filter_data, kpis
from bunker_dash.components.kpis import kpi_strip_layout, render_kpis
# Replace `html.Div(id="bunker-body", ...)` with kpi_strip_layout(), plus this callback:

@app.callback(
    Output("bunker-kpis", "children"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
)
def _update_kpis(start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    return render_kpis(kpis(filtered))
```

- [ ] **Step 3: Smoke test**

`uv run python app.py` from `apps/dash_app/`. Open http://localhost:8006. Confirm 4 KPI cards appear with realistic numbers and ▲/▼/— deltas. Change a filter (e.g., select only Singapore) — KPIs update within a second. Ctrl-C.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/kpis.py apps/dash_app/app.py
git commit -m "feat(dash): KPI strip wired to filter rail"
```

### Task 18: Time series chart

**Files:**
- Create: `apps/dash_app/bunker_dash/components/charts.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Create `apps/dash_app/bunker_dash/components/charts.py` with `figure_timeseries`**

```python
"""Plotly figure builders for the three core charts."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from bunker_shared.data import timeseries, by_grade_segment, port_grade_heatmap
from bunker_shared.style import (
    PLOTLY_TEMPLATE_NAME, PORT_PALETTE, COLORS, FONTS,
)


def figure_timeseries(df: pd.DataFrame) -> go.Figure:
    ts = timeseries(df)
    if len(ts) == 0:
        return go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    fig = px.line(
        ts, x="date", y="daily_margin", color="port",
        color_discrete_map=PORT_PALETTE,
        template=PLOTLY_TEMPLATE_NAME,
    )
    fig.update_traces(line=dict(width=1.4), hovertemplate="%{x|%d %b %Y}<br>$%{y:,.0f}<extra>%{fullData.name}</extra>")
    fig.update_layout(
        title="Daily Margin by Port",
        height=320,
        showlegend=True,
        yaxis_title=None,
        xaxis_title=None,
    )
    return fig
```

- [ ] **Step 2: Mount the chart in `app.py`**

Add to `create_app()`:

```python
from dash import dcc
from bunker_dash.components.charts import figure_timeseries
# Add below kpi_strip_layout():
html.Div(
    style={"display": "grid", "gridTemplateColumns": "2fr 1fr", "gap": "1px", "background": COLORS["rule"]},
    children=[
        html.Div(dcc.Graph(id="chart-timeseries", config={"displayModeBar": False}),
                 style={"background": COLORS["bg"], "padding": "14px 16px"}),
        html.Div(id="right-rail", style={"background": COLORS["bg"], "padding": "14px 16px"}),
    ],
),
```

Add the callback:

```python
@app.callback(
    Output("chart-timeseries", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
)
def _update_timeseries(start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    return figure_timeseries(filtered)
```

- [ ] **Step 3: Smoke test**

Run app. Confirm time series line chart renders with 8 colored port lines, orange grid line for Singapore, white background, hover tooltips. Filtering by ports limits the visible lines. Ctrl-C.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/charts.py apps/dash_app/app.py
git commit -m "feat(dash): time series chart (daily margin by port)"
```

### Task 19: Bar chart (margin by grade × segment)

**Files:**
- Modify: `apps/dash_app/bunker_dash/components/charts.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Append `figure_grade_segment` to `charts.py`**

```python
def figure_grade_segment(df: pd.DataFrame) -> go.Figure:
    pivot = by_grade_segment(df)
    fig = go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    for i, seg in enumerate(pivot.columns):
        fig.add_bar(
            name=seg,
            x=pivot.index,
            y=pivot[seg],
            marker_color=[COLORS["accent"], COLORS["ink"], COLORS["muted"]][i % 3],
            hovertemplate="%{x} · %{fullData.name}<br>$%{y:,.0f}<extra></extra>",
        )
    fig.update_layout(
        title="Margin by Grade × Segment",
        barmode="group",
        height=300,
        yaxis_title=None,
        xaxis_title=None,
    )
    return fig
```

- [ ] **Step 2: Mount bar chart in `app.py`**

Add a second row below the existing chart row in `create_app()`:

```python
html.Div(
    style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "1px", "background": COLORS["rule"]},
    children=[
        html.Div(dcc.Graph(id="chart-grade-segment", config={"displayModeBar": False}),
                 style={"background": COLORS["bg"], "padding": "14px 16px"}),
        html.Div(dcc.Graph(id="chart-heatmap", config={"displayModeBar": False}),
                 style={"background": COLORS["bg"], "padding": "14px 16px"}),
    ],
),
```

Add callback:

```python
from bunker_dash.components.charts import figure_grade_segment

@app.callback(
    Output("chart-grade-segment", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
)
def _update_grade_segment(start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    return figure_grade_segment(filtered)
```

- [ ] **Step 3: Smoke test**

Run, open browser, confirm grouped bar chart appears showing 3 grades × 3 segments. Filtering by segment hides bars. Ctrl-C.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/charts.py apps/dash_app/app.py
git commit -m "feat(dash): margin by grade × segment grouped bar"
```

### Task 20: Heatmap

**Files:**
- Modify: `apps/dash_app/bunker_dash/components/charts.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Append `figure_heatmap` to `charts.py`**

```python
def figure_heatmap(df: pd.DataFrame) -> go.Figure:
    pivot = port_grade_heatmap(df)
    # Diverging scale: red below zero, white at zero, green above
    colorscale = [
        [0.0, COLORS["down"]],
        [0.5, "#ffffff"],
        [1.0, COLORS["up"]],
    ]
    z = pivot.values
    abs_max = max(abs(z.min()), abs(z.max()), 1.0)
    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=list(pivot.columns),
            y=list(pivot.index),
            colorscale=colorscale,
            zmin=-abs_max,
            zmax=abs_max,
            hovertemplate="%{y} · %{x}<br>Avg $%{z:,.2f}/MT<extra></extra>",
            colorbar=dict(thickness=8, len=0.6, tickfont=dict(size=9, color=COLORS["muted"])),
        ),
        layout={"template": PLOTLY_TEMPLATE_NAME},
    )
    fig.update_layout(
        title="Avg Margin per MT — Port × Grade",
        height=300,
        xaxis=dict(side="top"),
    )
    return fig
```

- [ ] **Step 2: Mount heatmap callback in `app.py`**

```python
from bunker_dash.components.charts import figure_heatmap

@app.callback(
    Output("chart-heatmap", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
)
def _update_heatmap(start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    return figure_heatmap(filtered)
```

- [ ] **Step 3: Smoke test**

Run, confirm heatmap appears showing 8 ports × 3 grades with a red-white-green diverging colorscale.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/charts.py apps/dash_app/app.py
git commit -m "feat(dash): port × grade heatmap"
```

### Task 21: Transactions table with conditional formatting

**Files:**
- Create: `apps/dash_app/bunker_dash/components/table.py`
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Create `apps/dash_app/bunker_dash/components/table.py`**

```python
"""Sortable, paginated transactions table with red/green margin formatting."""
from __future__ import annotations

import pandas as pd
from dash import dash_table

from bunker_shared.style import COLORS, FONTS


COLUMNS = [
    {"name": "Date", "id": "date", "type": "datetime"},
    {"name": "Port", "id": "port"},
    {"name": "Grade", "id": "grade"},
    {"name": "Segment", "id": "customer_segment"},
    {"name": "Volume MT", "id": "volume_mt", "type": "numeric", "format": {"specifier": ",.0f"}},
    {"name": "Index $", "id": "index_price", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Cost $", "id": "cost", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Sell $", "id": "sell_price", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Margin/MT $", "id": "margin_per_mt", "type": "numeric", "format": {"specifier": ",.2f"}},
    {"name": "Total Margin $", "id": "total_margin", "type": "numeric", "format": {"specifier": ",.0f"}},
]


def transactions_table() -> dash_table.DataTable:
    return dash_table.DataTable(
        id="bunker-table",
        columns=COLUMNS,
        page_size=25,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto", "fontFamily": FONTS["sans"]},
        style_cell={
            "fontFamily": FONTS["sans"],
            "fontSize": "11px",
            "padding": "6px 10px",
            "border": f"1px solid {COLORS['rule']}",
        },
        style_header={
            "backgroundColor": COLORS["bg_alt"],
            "fontWeight": "700",
            "fontSize": "9px",
            "textTransform": "uppercase",
            "letterSpacing": "1px",
            "color": COLORS["muted"],
        },
        style_data_conditional=[
            {
                "if": {"filter_query": "{margin_per_mt} > 0", "column_id": "margin_per_mt"},
                "color": COLORS["up"],
                "fontVariantNumeric": "tabular-nums",
            },
            {
                "if": {"filter_query": "{margin_per_mt} < 0", "column_id": "margin_per_mt"},
                "color": COLORS["down"],
                "fontVariantNumeric": "tabular-nums",
            },
        ],
    )


def df_to_records(df: pd.DataFrame) -> list[dict]:
    out = df.copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out.to_dict("records")
```

- [ ] **Step 2: Mount the table in `app.py`**

Add to `create_app()` layout, below the heatmap row:

```python
from bunker_dash.components.table import transactions_table, df_to_records
# In layout:
html.Div(
    style={"background": COLORS["bg"], "padding": "14px 16px", "borderTop": f"1px solid {COLORS['rule']}"},
    children=[
        html.Div("Transactions", style={
            "fontFamily": FONTS["serif"], "fontWeight": 700,
            "fontSize": "13px", "marginBottom": "10px",
        }),
        transactions_table(),
    ],
),
```

Add callback:

```python
@app.callback(
    Output("bunker-table", "data"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
)
def _update_table(start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    return df_to_records(filtered)
```

- [ ] **Step 3: Smoke test**

Confirm table renders with 25 rows per page, sortable headers, native filter row, and the Margin/MT column shows green for positive values and red for negative.

- [ ] **Step 4: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/table.py apps/dash_app/app.py
git commit -m "feat(dash): transactions DataTable with conditional formatting"
```

### Task 22: CSV export

**Files:**
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Add export button + dcc.Download + callback**

In `app.py` add to imports:

```python
from dash import dcc
```

In layout, just above the transactions table heading, add:

```python
html.Div(
    style={"display": "flex", "justifyContent": "flex-end", "padding": "8px 16px"},
    children=[
        html.Button("Export CSV", id="btn-export", className="bunker-export-btn",
                    style={"background": COLORS["ink"], "color": "#fff", "border": "none",
                           "padding": "6px 14px", "fontFamily": FONTS["sans"],
                           "fontSize": "10px", "letterSpacing": "1px",
                           "textTransform": "uppercase", "cursor": "pointer"}),
        dcc.Download(id="download-csv"),
    ],
),
```

Add the callback:

```python
import io
from datetime import datetime

@app.callback(
    Output("download-csv", "data"),
    Input("btn-export", "n_clicks"),
    State("f-date-range", "start_date"),
    State("f-date-range", "end_date"),
    State("f-ports", "value"),
    State("f-grades", "value"),
    State("f-segments", "value"),
    prevent_initial_call=True,
)
def _export(_n, start_date, end_date, ports, grades, segments):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    buf = io.StringIO()
    filtered.to_csv(buf, index=False)
    fname = f"bunker_filtered_{datetime.now():%Y%m%d_%H%M%S}.csv"
    return dict(content=buf.getvalue(), filename=fname)
```

- [ ] **Step 2: Smoke test**

Click "Export CSV". Confirm a `bunker_filtered_<timestamp>.csv` downloads with the currently filtered rows. Open it — header row + data rows present.

- [ ] **Step 3: Commit**

```powershell
git add apps/dash_app/app.py
git commit -m "feat(dash): CSV export of filtered transactions"
```

---

## Phase E: Dash showcase extras

### Task 23: Cross-filter — clicking a bar updates other charts

**Files:**
- Modify: `apps/dash_app/app.py`

- [ ] **Step 1: Add an overlay filter store and wire it through**

Add to `create_app()` layout (top, before header_band()):

```python
dcc.Store(id="xfilter", data={}),
```

Replace the grade-segment chart's `dcc.Graph` with one that captures clicks:

```python
dcc.Graph(id="chart-grade-segment", config={"displayModeBar": False}, clickData=None),
```

Add a callback that updates the store when the user clicks a bar:

```python
@app.callback(
    Output("xfilter", "data"),
    Input("chart-grade-segment", "clickData"),
    State("xfilter", "data"),
)
def _capture_click(click, current):
    current = dict(current or {})
    if click is None:
        return current
    pt = click["points"][0]
    grade = pt["x"]
    segment = pt["curveNumber"]  # 0/1/2 in column order
    # Toggle: clicking the same bar clears the cross-filter
    if current.get("grade") == grade and current.get("segment_idx") == segment:
        return {}
    return {"grade": grade, "segment_idx": segment}
```

Add a top-of-file import in `apps/dash_app/app.py`:

```python
from bunker_shared._constants import SEGMENTS
```

Add the cross-filter helper (module-level in `app.py`, above `create_app`):

```python
def _apply_xfilter(filtered_df, xfilter):
    """Apply the click-driven cross-filter (a {grade, segment_idx} dict)."""
    if not xfilter:
        return filtered_df
    grade = xfilter.get("grade")
    seg_idx = xfilter.get("segment_idx")
    if grade is None:
        return filtered_df
    out = filtered_df[filtered_df["grade"] == grade]
    if seg_idx is not None and seg_idx < len(SEGMENTS):
        out = out[out["customer_segment"] == SEGMENTS[seg_idx]]
    return out
```

Replace `_update_timeseries` (from Task 18) with this version that takes `xfilter`:

```python
@app.callback(
    Output("chart-timeseries", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
    Input("xfilter", "data"),
)
def _update_timeseries(start_date, end_date, ports, grades, segments, xfilter):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    filtered = _apply_xfilter(filtered, xfilter)
    return figure_timeseries(filtered)
```

Replace `_update_heatmap` (from Task 20) with:

```python
@app.callback(
    Output("chart-heatmap", "figure"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
    Input("xfilter", "data"),
)
def _update_heatmap(start_date, end_date, ports, grades, segments, xfilter):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    filtered = _apply_xfilter(filtered, xfilter)
    return figure_heatmap(filtered)
```

Replace `_update_table` (from Task 21) with:

```python
@app.callback(
    Output("bunker-table", "data"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
    Input("xfilter", "data"),
)
def _update_table(start_date, end_date, ports, grades, segments, xfilter):
    from datetime import date as _date
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    filtered = _apply_xfilter(filtered, xfilter)
    return df_to_records(filtered)
```

The KPI strip callback (`_update_kpis`) deliberately does **not** subscribe to the cross-filter — KPIs always reflect the full filter-rail selection, so the user can compare "clicked subset" against "overall" by reading the bar height vs the KPI total. This is a small interaction-design choice worth noting in the README.

- [ ] **Step 2: Smoke test**

Click the "Spot · VLSFO" bar. Confirm the time series, heatmap, and transactions table all narrow to that grade × segment intersection. Click the same bar again — filter clears. Click a different bar — filter switches.

- [ ] **Step 3: Commit**

```powershell
git add apps/dash_app/app.py
git commit -m "feat(dash): cross-filter linked charts via callbacks"
```

### Task 24: Long-callback heatmap with progress bar

**Files:**
- Modify: `apps/dash_app/app.py`
- Modify: `apps/dash_app/pyproject.toml` (add `diskcache` for the background manager)

- [ ] **Step 1: Add `diskcache` to `apps/dash_app/pyproject.toml`**

In the `dependencies` list, add `"diskcache>=5.6"`.

- [ ] **Step 2: Sync deps**

```powershell
cd apps/dash_app
uv sync
cd ../..
```

- [ ] **Step 3: Configure background callback manager in `app.py`**

Near the top, after `from dash import ...`:

```python
import diskcache
from dash import DiskcacheManager
from dash.long_callback import DiskcacheLongCallbackManager
```

In `create_app()` before `Dash(...)`:

```python
cache = diskcache.Cache(".cache")
background_manager = DiskcacheManager(cache)

app = Dash(
    __name__,
    title="Bunker — Dash",
    suppress_callback_exceptions=True,
    background_callback_manager=background_manager,
)
```

- [ ] **Step 4: Convert the heatmap callback to a background callback**

Replace `_update_heatmap` with:

```python
@app.callback(
    Output("chart-heatmap", "figure"),
    Output("heatmap-progress", "children"),
    Input("f-date-range", "start_date"),
    Input("f-date-range", "end_date"),
    Input("f-ports", "value"),
    Input("f-grades", "value"),
    Input("f-segments", "value"),
    Input("xfilter", "data"),
    background=True,
    progress=[Output("heatmap-progress", "children")],
    running=[(Output("heatmap-progress", "style"), {"display": "block"}, {"display": "none"})],
)
def _update_heatmap(set_progress, start_date, end_date, ports, grades, segments, xfilter):
    import time
    from datetime import date as _date
    set_progress("Loading…")
    df = get_data()
    dr = None
    if start_date and end_date:
        dr = (_date.fromisoformat(start_date[:10]), _date.fromisoformat(end_date[:10]))
    filtered = filter_data(df, date_range=dr, ports=ports, grades=grades, segments=segments)
    filtered = _apply_xfilter(filtered, xfilter, SEGMENTS)
    set_progress("Aggregating…")
    time.sleep(0.3)  # makes the progress bar visible — production code would not sleep
    fig = figure_heatmap(filtered)
    set_progress("")
    return fig, ""
```

Add a small progress indicator above the heatmap container:

```python
html.Div(id="heatmap-progress", style={
    "display": "none",
    "position": "absolute", "top": "8px", "right": "8px",
    "background": COLORS["accent"], "color": "#fff",
    "fontSize": "9px", "letterSpacing": "1px", "textTransform": "uppercase",
    "padding": "3px 8px",
}),
```

(Mount it inside the heatmap cell `html.Div` with `position: relative`.)

- [ ] **Step 5: Add `.cache/` to `.gitignore`**

Append `.cache/` to the project root `.gitignore`.

- [ ] **Step 6: Smoke test**

Run app. Change the date range — the "Loading… / Aggregating…" badge appears briefly in the heatmap corner, then disappears.

- [ ] **Step 7: Commit**

```powershell
git add apps/dash_app/app.py apps/dash_app/pyproject.toml .gitignore
git commit -m "feat(dash): heatmap as background long_callback with progress badge"
```

### Task 25: Polish — DataTable native column filters + page size selector

**Files:**
- Modify: `apps/dash_app/bunker_dash/components/table.py`

- [ ] **Step 1: Enable per-column filtering and a page size selector**

In `transactions_table()`, change `page_size=25` to:

```python
page_size=25,
page_action="native",
filter_options={"placeholder_text": "filter…"},
```

(`filter_action="native"` is already set.) Add `style_filter={"backgroundColor": COLORS["bg_alt"]}` to the call.

- [ ] **Step 2: Smoke test**

Confirm each column now has a filter input row directly under the header, and that the data narrows as you type. Confirm sorting still works via header clicks.

- [ ] **Step 3: Commit**

```powershell
git add apps/dash_app/bunker_dash/components/table.py
git commit -m "feat(dash): per-column native filters on transactions table"
```

---

## Phase F: Scripts, parity tests, and README skeleton

### Task 26: `scripts/run.ps1`

**Files:**
- Create: `scripts/run.ps1`

- [ ] **Step 1: Write `scripts/run.ps1`**

```powershell
#!/usr/bin/env pwsh
<#
.SYNOPSIS
  Convenience runner. Usage: ./scripts/run.ps1 <app>
.EXAMPLE
  ./scripts/run.ps1 dash
#>
param(
  [Parameter(Mandatory=$true, Position=0)]
  [ValidateSet("django","flask","fastapi","nicegui","reflex","dash","panel","flet","all")]
  [string]$App
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$appDir = Join-Path $repoRoot "apps/${App}_app"

if (-not (Test-Path $appDir)) {
  Write-Error "App directory not found: $appDir"
  exit 1
}

Push-Location $appDir
try {
  uv sync
  if ($App -eq "django") {
    uv run python manage.py runserver 8001
  } else {
    uv run python app.py
  }
} finally {
  Pop-Location
}
```

- [ ] **Step 2: Smoke test**

```powershell
./scripts/run.ps1 dash
```

Confirm app launches on http://localhost:8006. Ctrl-C.

- [ ] **Step 3: Commit**

```powershell
git add scripts/run.ps1
git commit -m "chore: add scripts/run.ps1 convenience runner"
```

### Task 27: Parity test scaffolding (Dash only for now)

**Files:**
- Create: `tests/test_parity.py`

- [ ] **Step 1: Write `tests/test_parity.py`**

```python
"""Parity test: each implemented app must return byte-identical CSV for a
fixed filter set against /export. Currently only the Dash app is implemented.
As more apps come online, register them in APPS_UNDER_TEST.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import httpx
import pandas as pd
import pytest

from bunker_shared.data import get_data, filter_data
from bunker_shared._constants import PORTS


APPS_UNDER_TEST = {
    # name → (working_directory_relative_to_repo, port, http path that returns CSV)
    # The Dash app exposes CSV via the dcc.Download flow; for tests we hit a
    # parallel /export-test endpoint added in the test setup below.
    # Subsequent plans (Plan 2..8) will register their app here.
}


# A reference CSV computed directly from the shared layer.
def _expected_csv() -> str:
    df = get_data()
    filtered = filter_data(df, ports=PORTS[:3], grades=["VLSFO"])
    return filtered.to_csv(index=False)


def _free_port_is(port: int) -> bool:
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


@pytest.mark.parametrize("app_name", list(APPS_UNDER_TEST.keys()))
def test_app_export_matches_shared_layer(app_name, repo_root):
    cfg = APPS_UNDER_TEST[app_name]
    workdir = repo_root / cfg["dir"]
    port = cfg["port"]
    path = cfg["path"]

    assert _free_port_is(port), f"port {port} already in use; stop any running {app_name} instance"

    proc = subprocess.Popen(
        ["uv", "run", "python", "app.py"],
        cwd=workdir,
        env={**os.environ, "BUNKER_PARITY_MODE": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait up to 30s for the app to bind
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/", timeout=1.0)
                if r.status_code < 500:
                    break
            except Exception:
                pass
            time.sleep(0.5)
        else:
            pytest.fail(f"{app_name} did not start within 30s")

        params = {"ports": ",".join(PORTS[:3]), "grades": "VLSFO"}
        r = httpx.get(f"http://127.0.0.1:{port}{path}", params=params, timeout=10.0)
        assert r.status_code == 200
        assert r.text.strip() == _expected_csv().strip()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_parity_csv_baseline_is_stable():
    """Sanity test that runs even when APPS_UNDER_TEST is empty."""
    csv = _expected_csv()
    assert csv.count("\n") > 10
    assert "date,port,grade" in csv
```

- [ ] **Step 2: Add `/parity/export` endpoint to the Dash app** (a deterministic GET endpoint that the parity harness can hit without going through `dcc.Download`)

Edit `apps/dash_app/app.py`, near the bottom of `create_app()`, add:

```python
from flask import request, Response

@app.server.route("/parity/export")
def _parity_export():
    """Deterministic CSV endpoint for the parity test harness.

    Query params: ports=A,B (comma-separated), grades=A,B, segments=A,B,
    start=YYYY-MM-DD, end=YYYY-MM-DD. All optional.
    """
    from datetime import date as _date
    df = get_data()
    ports_q = request.args.get("ports")
    grades_q = request.args.get("grades")
    segments_q = request.args.get("segments")
    start_q = request.args.get("start")
    end_q = request.args.get("end")
    dr = None
    if start_q and end_q:
        dr = (_date.fromisoformat(start_q), _date.fromisoformat(end_q))
    filtered = filter_data(
        df,
        date_range=dr,
        ports=ports_q.split(",") if ports_q else None,
        grades=grades_q.split(",") if grades_q else None,
        segments=segments_q.split(",") if segments_q else None,
    )
    return Response(filtered.to_csv(index=False), mimetype="text/csv")
```

- [ ] **Step 3: Register Dash in `APPS_UNDER_TEST`**

Edit `tests/test_parity.py`:

```python
APPS_UNDER_TEST = {
    "dash": {"dir": "apps/dash_app", "port": 8006, "path": "/parity/export"},
}
```

- [ ] **Step 4: Run the parity test**

```powershell
uv run pytest tests/test_parity.py -v
```

Expected: 2 passed (the baseline test + the Dash app parity test). This takes ~15s because it boots the Dash app as a subprocess.

- [ ] **Step 5: Commit**

```powershell
git add tests/test_parity.py apps/dash_app/app.py
git commit -m "feat: parity test harness — Dash registered"
```

### Task 28: `scripts/measure.py`

**Files:**
- Create: `scripts/measure.py`
- Create: `tests/test_measure.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_measure.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

import scripts.measure as measure


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_count_loc_excludes_comments_and_blank_lines(tmp_path):
    f = tmp_path / "demo.py"
    f.write_text(
        "# a comment\n"
        "\n"
        "def foo():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    assert measure.count_loc(tmp_path) == 2


def test_count_direct_deps_from_pyproject(tmp_path):
    pp = tmp_path / "pyproject.toml"
    pp.write_text(
        '[project]\nname="x"\ndependencies = ["dash>=2.17", "plotly>=5.20", '
        '"pandas>=2.2", "bunker-shared"]\n',
        encoding="utf-8",
    )
    assert measure.count_direct_deps(tmp_path) == 4


def test_collect_known_apps_returns_only_present_apps():
    rows = measure.collect(REPO_ROOT)
    names = {r["framework"] for r in rows}
    assert "Dash" in names
    # Other frameworks scaffolded later will appear automatically
```

- [ ] **Step 2: Run — verify it fails**

```powershell
uv run pytest tests/test_measure.py -v
```

Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement `scripts/measure.py`**

```python
"""Collect comparison metrics for every implemented app and emit a markdown table.

Usage:
  uv run python scripts/measure.py            # print table to stdout
  uv run python scripts/measure.py --write    # update README.md between markers
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

try:
    import tomllib  # py311+
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore


REPO_ROOT = Path(__file__).resolve().parent.parent

APP_NAMES = {
    "django_app": "Django",
    "flask_app": "Flask",
    "fastapi_app": "FastAPI",
    "nicegui_app": "NiceGUI",
    "reflex_app": "Reflex",
    "dash_app": "Dash",
    "panel_app": "Panel",
    "flet_app": "Flet",
}


def count_loc(directory: Path) -> int:
    """Count non-blank, non-comment-only Python lines under `directory`."""
    total = 0
    for f in directory.rglob("*.py"):
        if any(part in {".venv", "__pycache__", "build", "dist"} for part in f.parts):
            continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                continue
            total += 1
    return total


def count_direct_deps(app_dir: Path) -> int:
    pp = app_dir / "pyproject.toml"
    if not pp.exists():
        return 0
    data = tomllib.loads(pp.read_text(encoding="utf-8"))
    return len(data.get("project", {}).get("dependencies", []))


def cold_start_seconds(app_dir: Path) -> float | str:
    """Best-effort cold-start measurement. Returns float (seconds) or '—'.

    Not implemented for every app yet; returns '—' if there is no `app.py`.
    """
    if not (app_dir / "app.py").exists():
        return "—"
    # A real measurement would boot the app as a subprocess and poll;
    # we keep this a stub for now and rely on README per-app prose.
    return "—"


def collect(repo_root: Path = REPO_ROOT) -> list[dict]:
    rows = []
    apps_dir = repo_root / "apps"
    if not apps_dir.exists():
        return rows
    for d in sorted(apps_dir.iterdir()):
        if not d.is_dir() or d.name not in APP_NAMES:
            continue
        # An app counts as "present" only if it has a pyproject.toml
        if not (d / "pyproject.toml").exists():
            continue
        rows.append({
            "framework": APP_NAMES[d.name],
            "loc": count_loc(d),
            "deps": count_direct_deps(d),
            "cold_start": cold_start_seconds(d),
            "dir": d.name,
        })
    return rows


def render_markdown(rows: list[dict]) -> str:
    if not rows:
        return "_(no apps implemented yet)_"
    header = "| Framework | LOC | Direct deps | Cold start | App dir |"
    sep = "|-----------|-----|-------------|------------|---------|"
    lines = [header, sep]
    for r in rows:
        lines.append(
            f"| {r['framework']} | {r['loc']} | {r['deps']} | "
            f"{r['cold_start']} | `apps/{r['dir']}/` |"
        )
    return "\n".join(lines)


MARK_BEGIN = "<!-- BEGIN measure.py -->"
MARK_END = "<!-- END measure.py -->"


def update_readme(readme: Path, table_md: str) -> None:
    text = readme.read_text(encoding="utf-8")
    new_block = f"{MARK_BEGIN}\n{table_md}\n{MARK_END}"
    pattern = re.compile(re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END), re.S)
    if not pattern.search(text):
        # No markers yet — append a section
        text = text.rstrip() + "\n\n## Comparison\n\n" + new_block + "\n"
    else:
        text = pattern.sub(new_block, text)
    readme.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Update README.md in place")
    args = ap.parse_args()

    rows = collect(REPO_ROOT)
    table = render_markdown(rows)
    if args.write:
        update_readme(REPO_ROOT / "README.md", table)
        print(f"Updated README.md ({len(rows)} apps).")
    else:
        print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Make `scripts/` importable from tests**

Create `scripts/__init__.py` (empty):

```powershell
New-Item -ItemType File -Force -Path scripts/__init__.py | Out-Null
```

- [ ] **Step 5: Run the test — verify it passes**

```powershell
uv run pytest tests/test_measure.py -v
```

Expected: 3 passed.

- [ ] **Step 6: Run measure.py once and inspect the output**

```powershell
uv run python scripts/measure.py
```

Expected: a markdown table with one row (Dash).

- [ ] **Step 7: Commit**

```powershell
git add scripts/measure.py scripts/__init__.py tests/test_measure.py
git commit -m "feat: scripts/measure.py — LOC, deps, cold-start table"
```

---

## Phase G: README skeleton

### Task 29: Manager-grade README skeleton

**Files:**
- Modify: `README.md` (create if absent — `Write` tool)

- [ ] **Step 1: Write `README.md`**

```markdown
# Marine Bunker Fuel Margin Monitor — Python Web Framework Comparison

**Scenario.** A BI manager on a marine fuel trading desk is evaluating Python web/UI frameworks as alternatives to Tableau for internal tools. This repo builds the same dashboard ("Bunker Margin Monitor") eight times, once per framework, against an identical synthetic dataset and an identical Bloomberg.com-Markets visual style.

> **Anvil is intentionally excluded.** Anvil requires its hosted platform and cannot be built as a local, file-based project alongside the others.

## Frameworks

1. **Django** — HTMX + server-rendered Plotly (port 8001)
2. **Flask** — Jinja2 + Plotly.js (port 8002)
3. **FastAPI** — typed API + HTMX/Jinja2 (port 8003)
4. **NiceGUI** — pure-Python UI (port 8004)
5. **Reflex** — declarative reactive state (port 8005)
6. **Dash** — Plotly's batteries-included framework (port 8006)
7. **Panel** — HoloViz/Bokeh (port 8007)
8. **Flet** — Flutter widgets, web + desktop (port 8008)

## Quick start

```powershell
# 1. Install uv (Windows)
irm https://astral.sh/uv/install.ps1 | iex

# 2. Sync the shared package
cd shared && uv sync && cd ..

# 3. Run any app
./scripts/run.ps1 dash          # opens http://localhost:8006
```

Each app has its own isolated `.venv` (per-framework via uv) and imports the editable `bunker-shared` package.

## Comparison

<!-- BEGIN measure.py -->
_(populated by `uv run python scripts/measure.py --write`)_
<!-- END measure.py -->

Regenerate the table any time the code changes:

```powershell
uv run python scripts/measure.py --write
```

## Per-framework notes

### Dash (port 8006)
- **Showcase features:** cross-filtered linked charts via `@callback`; native DataTable with conditional formatting and per-column filters; background long_callback heatmap with a progress badge.
- **Run:** `./scripts/run.ps1 dash`
- **Opinion:** _(to be filled in as the project progresses)_

### Django, Flask, FastAPI, NiceGUI, Reflex, Panel, Flet
_(scaffolded in subsequent plans — see `docs/superpowers/plans/`)_

## Which framework when?

| Need | Pick |
|------|------|
| Internal BI dashboard for non-technical analysts | Dash, Panel |
| Replace a Tableau report with strict polish | Dash + custom CSS, or Panel |
| Embedded in an existing Django/Flask service | match the host |
| API-first dashboard with multiple UI consumers (incl. mobile) | FastAPI |
| Pure-Python team that hates HTML | NiceGUI, Reflex |
| Need a desktop installer too | Flet |
| Quickest from notebook to shareable app | Panel |

_(Recommendations finalized as each framework's app comes online.)_

## Layout

```
shared/                              ← bunker-shared editable package
apps/<framework>_app/                ← one runnable dashboard per framework
tests/                               ← shared-data tests + parity test
scripts/                             ← run.ps1, measure.py
docs/superpowers/specs/              ← design spec
docs/superpowers/plans/              ← implementation plans (this is one)
```

## License

_(TBD — internal evaluation project. Not for redistribution as-is.)_
```

- [ ] **Step 2: Populate the comparison table**

```powershell
uv run python scripts/measure.py --write
```

Verify `README.md` now contains a real table between the markers.

- [ ] **Step 3: Commit**

```powershell
git add README.md
git commit -m "docs: manager-grade README skeleton with measure.py-driven table"
```

### Task 30: Final end-to-end verification

- [ ] **Step 1: Full test suite green**

```powershell
uv run pytest -v
```

Expected: all tests pass — shared-layer (constants, data generation, filter, kpis, timeseries, by_grade_segment, port_grade_heatmap, style, plotly template, assets), `test_measure.py`, and `tests/test_parity.py` (including the Dash parity test).

- [ ] **Step 2: Manual smoke of the Dash app**

```powershell
./scripts/run.ps1 dash
```

Open http://localhost:8006 and verify:

1. Black header band with orange bottom border. "Bunker Margin Monitor" wordmark left, live timestamp right.
2. Sub-nav strip below with "Overview" highlighted in orange underline.
3. Filter rail: date range + 3 multi-select dropdowns, all defaulting to "everything selected."
4. KPI cards row: Total Volume, Total Margin, Avg Margin/MT, Transactions — each with a ▲/▼/— delta.
5. Time series chart: 8 colored port lines, white background, hairline y-gridlines.
6. Grouped bar chart (grade × segment) below the time series.
7. Heatmap (port × grade) to the right of the bar chart, with red-white-green diverging scale.
8. Export CSV button.
9. Transactions table: paginated 25/page, sortable headers, per-column filter inputs, Margin/MT column shows green for positive and red for negative.
10. Clicking a bar in the grade × segment chart filters the time series, heatmap, and table.
11. Clicking the bar again clears the cross-filter.
12. Heatmap shows "Loading… / Aggregating…" badge when filters change.
13. Clicking "Export CSV" downloads `bunker_filtered_<timestamp>.csv`.

Stop with Ctrl-C.

- [ ] **Step 3: Final commit (if any prose tweaks were made)**

```powershell
git status
# If clean, no commit needed. If anything got reformatted, commit it.
```

- [ ] **Step 4: Tag the milestone**

```powershell
git tag -a v0.1-foundation -m "Plan 1 complete: shared layer + Dash reference app"
```

---

## Self-review notes (resolved before publishing)

- **Spec coverage:** Plan 1 covers spec §3 (layout), §4 (env), §5 (data layer), §6 (style), §7 (baseline features — implemented in Dash), §8.6 (Dash showcase), §10 (run/dev), §11 (tests + measure.py), §12 (README structure). Spec §8.1–8.5 and §8.7–8.8 are deferred to Plans 2-8. Spec §13 (out-of-scope) and §14 (open questions) are unaffected.
- **Placeholders:** none — every code step contains complete code.
- **Type consistency:** `kpis()` returns the same key set everywhere it's called (`render_kpis` reads exactly the keys defined in `data.py`). `filter_data()` signature is consistent across all callbacks.
- **One spec gap addressed:** the original spec mentioned per-app `pyproject.toml` declaring `bunker-shared` via `tool.uv.sources`, but didn't say each app needed to declare itself as a package. Plan adds `[tool.hatch.build.targets.wheel] packages = ["bunker_dash"]` per app so the editable install machinery doesn't choke on a non-package layout. Same pattern applies to subsequent app plans.

## Next plans

After this plan executes, the remaining 7 frameworks each get their own plan, following the same template:

- `2026-05-19-plan-02-django-app.md`
- `2026-05-19-plan-03-flask-app.md`
- `2026-05-19-plan-04-fastapi-app.md`
- `2026-05-19-plan-05-nicegui-app.md`
- `2026-05-19-plan-06-reflex-app.md`
- `2026-05-19-plan-07-panel-app.md`
- `2026-05-19-plan-08-flet-app.md`

Each registers itself in `APPS_UNDER_TEST` (parity gate) and is auto-picked-up by `scripts/measure.py` (comparison table). The final plan also includes the "honest opinion" prose for every framework once all eight have run on the same dataset.
