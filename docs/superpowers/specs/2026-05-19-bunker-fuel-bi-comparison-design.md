# Bunker Fuel BI Framework Comparison — Design

**Status:** Draft for review
**Date:** 2026-05-19
**Author:** Carlos (csalusmc@gmail.com) with Claude

## 1. Scenario

A BI manager on a marine fuel trading desk is evaluating Python web/UI frameworks as a replacement for or supplement to Tableau for internal tools. To compare them fairly, the same dashboard ("Marine Bunker Fuel Margin Monitor") is built **eight times**, once in each framework, against an identical synthetic dataset and an identical visual style guide. The deliverable is:

1. Eight runnable apps in `apps/<framework>_app/`.
2. One shared package `bunker-shared/` containing the data layer and visual style guide so all eight apps render the same numbers in the same look.
3. A `README.md` at the repo root that is a manager-grade comparison report including an auto-generated metrics table and a "which framework when?" recommendation matrix.

**Anvil is explicitly excluded.** Anvil requires its hosted platform and cannot be built as a local, file-based project alongside the others. The README mentions this and why.

## 2. Frameworks in scope

1. **Django** — HTMX + server-rendered Plotly
2. **Flask** — Jinja2 + Plotly.js on the frontend
3. **FastAPI** — typed API backend + HTMX/Jinja2 frontend served from the same app
4. **NiceGUI** — pure-Python UI, native widgets
5. **Reflex** — declarative reactive state, Recharts
6. **Dash (Plotly)** — `dcc.Graph` + `@callback`
7. **Panel (HoloViz)** — HoloViews + Bokeh, `@pn.depends`
8. **Flet** — Flutter widgets, web + desktop

## 3. Repository layout

```
new_python_framework/
├── shared/                          ← editable installable package
│   ├── pyproject.toml               (name = "bunker-shared")
│   └── bunker_shared/
│       ├── __init__.py
│       ├── data.py                  ← synthetic data + filter/KPI API
│       ├── style.py                 ← Bloomberg palette + Plotly template
│       ├── assets/
│       │   ├── bunker.css           ← shared CSS for HTMX/Jinja apps
│       │   └── logo.svg
│       └── data.parquet             ← generated on first import, cached
├── apps/
│   ├── django_app/
│   ├── flask_app/
│   ├── fastapi_app/
│   ├── nicegui_app/
│   ├── reflex_app/
│   ├── dash_app/
│   ├── panel_app/
│   └── flet_app/
├── tests/
│   ├── test_shared.py               ← snapshot tests on shared data layer
│   └── test_parity.py               ← all 8 apps return identical CSV
├── docs/superpowers/specs/          ← this file
├── scripts/
│   ├── run.ps1                      ← convenience: `./run.ps1 dash`
│   └── measure.py                   ← collects LOC, deps, cold-start
└── README.md
```

## 4. Environment strategy

Per-app virtualenvs managed by **uv**. Each `apps/<name>/pyproject.toml` declares its framework deps and an editable dependency on the shared package:

```toml
[project]
name = "bunker-dash"
dependencies = ["dash>=2.17", "plotly>=5.20", "pandas>=2.2"]

[tool.uv.sources]
bunker-shared = { path = "../../shared", editable = true }
```

This means:

- Each app's deps are isolated — no risk of Reflex pinning a version Panel hates.
- Editing `shared/bunker_shared/data.py` is immediately visible to every app on next reload.
- The synthetic dataset is generated exactly once (first call to `get_data()` in any app), persisted to `shared/bunker_shared/data.parquet`, and every other app reads the same file.

Ports are pinned per-app so several apps can run side-by-side for visual comparison:

| App | Port |
|-----|------|
| Django | 8001 |
| Flask | 8002 |
| FastAPI | 8003 |
| NiceGUI | 8004 |
| Reflex | 8005 |
| Dash | 8006 |
| Panel | 8007 |
| Flet (web) | 8008 |

## 5. Shared data layer (`bunker_shared.data`)

**Constants:**

```python
PORTS    = ["Singapore", "Rotterdam", "Fujairah", "Houston",
            "Panama", "Gibraltar", "Algeciras", "Hong Kong"]
GRADES   = ["VLSFO", "HSFO", "MGO"]
SEGMENTS = ["Spot", "Contract", "Reseller"]
SEED     = 42
N_ROWS   = 5000
START_DATE = date(2024, 5, 1)         # 24 months ending today
```

**Synthetic data generation** (called once, cached to parquet):

- ~5,000 rows of daily bunker fuel transactions over 24 months.
- For each row: random port, random grade, random segment, random `volume_mt` (lognormal, mean ≈ 800 MT, capped 50–5000), `index_price` per (port, grade, month) following a smooth-with-noise trajectory, `cost = index_price * (1 + small_noise)`, `sell_price = cost + margin_signal` where `margin_signal` depends on segment (Spot widest, Contract narrowest) and grade (MGO highest avg).
- `margin_per_mt = sell_price - cost`
- `total_margin = margin_per_mt * volume_mt`
- Fixed `random.seed(SEED)` so the dataset is byte-identical across all apps and across runs.

**Public API:**

```python
@lru_cache(maxsize=1)
def get_data() -> pd.DataFrame: ...
# Returns the full dataframe. First call generates + writes parquet.
# Subsequent calls in any process read parquet directly.

def filter_data(
    df: pd.DataFrame,
    date_range: tuple[date, date] | None = None,
    ports: list[str] | None = None,
    grades: list[str] | None = None,
    segments: list[str] | None = None,
) -> pd.DataFrame: ...

def kpis(df: pd.DataFrame) -> dict:
    # {"total_volume_mt": float, "total_margin": float,
    #  "avg_margin_per_mt": float, "n_tx": int,
    #  "total_volume_delta_pct": float, "total_margin_delta_pct": float,
    #  "avg_margin_per_mt_delta_pct": float}
    # Deltas computed vs the equivalently-sized prior window.

def timeseries(df: pd.DataFrame) -> pd.DataFrame:
    # Long format: date, port, daily_margin

def by_grade_segment(df: pd.DataFrame) -> pd.DataFrame:
    # Pivot: index=grade, columns=segment, values=total_margin

def port_grade_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    # Pivot: index=port, columns=grade, values=avg_margin_per_mt
```

## 6. Shared style layer (`bunker_shared.style`)

**Palette** (locked, used by every app):

```python
COLORS = {
    "bg":        "#ffffff",
    "bg_alt":    "#f4f4f2",
    "ink":       "#0a0a0a",
    "muted":     "#666666",
    "rule":      "#e4e4e0",
    "accent":    "#fa5300",   # Bloomberg orange — top divider, primary chart line, active nav
    "up":        "#0a8754",
    "down":      "#c5283d",
    "header_bg": "#000000",
}
FONTS = {
    "serif":     'Georgia, "Times New Roman", serif',
    "sans":      'Inter, "Helvetica Neue", Arial, sans-serif',
    "tnum":      "tabular-nums",
}
PORT_PALETTE = {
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

**Plotly template** (`PLOTLY_TEMPLATE`): white paper background, no x-axis gridlines, hairline `#e4e4e0` y-axis gridlines, Georgia titles, Inter ticks, `PORT_PALETTE` as the discrete color sequence, hover label with white bg + ink text + accent border.

**Shared CSS** (`bunker_shared/assets/bunker.css`): a small (~120 line) sheet defining the header band, sub-nav, KPI card grid, hairline-divided tables, mono-tabular numerics, up/down color classes, transaction-table conditional formatting. Imported by Django, Flask, FastAPI apps via `<link>`. Native-widget apps (NiceGUI, Reflex, Dash, Panel, Flet) translate the palette into their own theming layer rather than loading the CSS directly.

## 7. Shared baseline feature set (identical across all 8 apps)

Every app implements:

1. **Top header bar** — black band, "Bunker" wordmark (Georgia bold) + "Margin Monitor" label (Inter caps), orange 3px bottom border, live timestamp on the right. The timestamp is purely cosmetic — it ticks every second on the client; it does **not** trigger a data refetch (filter-driven only, per §13 "Out of scope").
2. **Sub-nav** — Overview / By Port / By Grade / Transactions; active tab has orange underline.
3. **Filter rail** — date range picker, multi-select port, multi-select grade, multi-select segment. Defaults: full 24-month range, all ports, all grades, all segments.
4. **KPI strip** — Total Volume (MT), Total Margin ($), Avg Margin/MT, # Transactions. Each card shows the value and a ▲/▼ delta vs the equivalently-sized prior window.
5. **Time series chart** — daily total margin, one line per port (using `PORT_PALETTE`).
6. **Bar chart** — margin by fuel grade, grouped by customer segment.
7. **Heatmap** — avg margin/MT, ports (rows) × grades (cols), white-to-orange diverging if all positive; red-to-white-to-green if mixed.
8. **Transactions table** — sortable, paginated, with conditional formatting on the `margin_per_mt` column (text color: `#0a8754` if ≥0, `#c5283d` if <0).
9. **Export filtered CSV button** — downloads the currently-filtered dataframe as `bunker_filtered_<timestamp>.csv`.

When filters change, the KPI strip, all three charts, and the transactions table all update.

## 8. Showcase extras per framework

Each app implements the baseline above **plus** several extras that demonstrate what that specific framework is uniquely good at. The README documents each one with a screenshot and a one-paragraph "why this matters" note.

### 8.1 Django (`apps/django_app`, port 8001)
- Django admin auto-exposed at `/admin/` for the transactions queryset — instant CRUD on the synthetic data without writing forms.
- Class-based views (`ListView`, `TemplateView`) and Django forms for the filter rail.
- `@cache_page` on the heatmap view with cache invalidation tied to the filter query string.
- Charts: server-rendered Plotly figures emitted as JSON, mounted client-side by HTMX-swapped `<div>`s.

### 8.2 Flask (`apps/flask_app`, port 8002)
- Blueprints (`views/`, `api/`, `exports/`) showing how Flask scales structurally past a single file.
- Flask-Login stub on a `/settings/` page demonstrating the "Flask + N extensions" pattern.
- Server-Sent Events stream at `/stream/headlines` pushing a hard-coded list of fake market headlines (rotated every few seconds, no real data source) into a marquee strip above the sub-nav — demonstrates Flask's flexibility for ad-hoc realtime without WebSockets.
- Charts: Plotly.js on the frontend, JSON figures from `/api/figures/*`.

### 8.3 FastAPI (`apps/fastapi_app`, port 8003)
- Full OpenAPI / Swagger UI at `/docs` exposing every filter and aggregation as typed JSON endpoints — the dashboard literally consumes its own public API via HTMX.
- Pydantic models for every filter and KPI response.
- `asyncio.gather` on the three chart aggregations so they compute in parallel.
- Charts: Plotly.js on the frontend, JSON from typed endpoints.

### 8.4 NiceGUI (`apps/nicegui_app`, port 8004)
- Full UI written in pure Python — **zero hand-written HTML**. The most striking demo of "Python only."
- Cross-filter interaction: clicking a port row in the heatmap updates the time series and transactions table without a visible network roundtrip.
- `ui.dialog` "Drill into transaction" modal triggered by clicking any table row.
- Charts: `ui.plotly` with the shared `PLOTLY_TEMPLATE`.

### 8.5 Reflex (`apps/reflex_app`, port 8005)
- Pure-Python state class with `rx.var` computed properties — declarative reactive state demonstration.
- Built-in routing for `/`, `/port/[port]`, `/grade/[grade]` deep links.
- `rx.upload` letting the user drop a CSV of new transactions that get merged into the in-memory view.
- Charts: Recharts via `rx.recharts` (deliberately not Plotly — evaluates Reflex's native React-charts story).

### 8.6 Dash (`apps/dash_app`, port 8006)
- Cross-filtered linked charts via `@callback` — clicking a bar in the grade-by-segment chart filters every other chart on the page.
- `dash_table.DataTable` with native conditional formatting + pagination + per-column filters.
- `dash.long_callback` running the heatmap aggregation in a background process with a progress bar.
- Charts: `dcc.Graph` with the shared `PLOTLY_TEMPLATE`.

### 8.7 Panel (`apps/panel_app`, port 8007)
- `@pn.depends` reactive bindings wiring widgets to charts in 3-line declarations.
- HoloViews box-select tool on the time series that filters the transactions table.
- Same module runs in Jupyter via `pn.serve(notebook=True)` — README shows the notebook→app continuity.
- Charts: HoloViews + Bokeh (deliberately not Plotly — evaluates the HoloViz stack).

### 8.8 Flet (`apps/flet_app`, port 8008 for web)
- Same `main()` runs as a desktop window (`ft.app(target=main)`) **and** as a web app (`ft.app(target=main, view=ft.WEB_BROWSER)`). README shows both screenshots.
- Native Flutter scrolling and animations on KPI cards.
- Windows system tray icon showing the current Total Margin (desktop mode only).
- Charts: `ft.LineChart`, `ft.BarChart` native (deliberately not Plotly — evaluates Flet's native chart story).

## 9. Data flow

```
                 ┌────────────────────────────┐
                 │   shared/bunker_shared/    │
                 │   ├─ data.py  (lru_cache)  │
                 │   ├─ style.py              │
                 │   ├─ assets/bunker.css     │
                 │   └─ data.parquet (cache)  │
                 └────────────┬───────────────┘
                              │ editable install via uv
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
   ┌────▼─────┐         ┌─────▼─────┐         ┌─────▼─────┐
   │ Django   │   ...   │  Dash     │   ...   │  Flet     │
   │ (8001)   │         │  (8006)   │         │  (8008)   │
   └──────────┘         └───────────┘         └───────────┘
```

Each app: receives filter inputs from its UI → calls `filter_data()` → passes the filtered df to `kpis()`, `timeseries()`, `by_grade_segment()`, `port_grade_heatmap()` → renders the four results through its native widget vocabulary → returns the filtered df verbatim on CSV export.

The **only** code that knows how to compute a margin or a KPI lives in `bunker_shared.data`. Apps are pure view layers.

## 10. Run / dev experience

**One-time setup:**

```powershell
# Install uv (Windows): irm https://astral.sh/uv/install.ps1 | iex
cd shared
uv sync                                    # installs bunker-shared
```

**Running an app:**

```powershell
cd apps/dash_app
uv sync                                    # installs framework + bunker-shared (editable)
uv run python app.py
```

**Convenience runner:**

```powershell
./scripts/run.ps1 dash                     # cd apps/dash_app; uv run python app.py
./scripts/run.ps1 all                      # launches each in a new terminal (Windows Terminal `wt` tabs)
```

## 11. Testing strategy

This is a comparison project, not a production system. Tests verify **parity**, not coverage:

- **`tests/test_shared.py`** — snapshot tests on `get_data()`, `kpis()`, `timeseries()`, `by_grade_segment()`, `port_grade_heatmap()` against checked-in expected outputs. Guarantees the data layer never silently drifts.
- **`tests/test_parity.py`** — for each app: start it as a subprocess on its pinned port, hit its CSV export endpoint (or, for Flet desktop, scrape the rendered table) with a fixed filter set, assert all 8 responses are byte-identical CSV. This is the single test that proves all 8 apps render the same numbers. Slow (~30s); run on CI and ad-hoc.
- **`scripts/measure.py`** — not a test, but the metrics collector. Counts:
  - LOC per app (excluding vendored assets, generated migrations)
  - Direct dependency count from each `pyproject.toml`
  - Cold-start time (time from `uv run` to first 200 response on the app's port)

  Output: a markdown table written **between two marker comments** in `README.md`:

  ```
  <!-- BEGIN measure.py -->
  ...table written by scripts/measure.py...
  <!-- END measure.py -->
  ```

  `measure.py` replaces only the content between those markers, so the table stays accurate as code evolves without disturbing the surrounding prose.

## 12. README structure (the manager-grade deliverable)

```
1. Scenario — BI manager evaluating Tableau alternatives
2. Note on Anvil — skipped, hosted-only, can't be built locally
3. Quick start — install uv, run an app
4. Auto-generated comparison table (from scripts/measure.py)
       framework | LOC | direct deps | cold start | hot reload | deploy target | license
5. Per-framework section (one per app):
       - How to run
       - Showcase features (with screenshots)
       - 3-bullet honest opinion (what's good, what surprised me, what would frustrate a team)
6. "Which framework when?" recommendation matrix
       - Internal BI dashboard for non-technical analysts: Dash, Panel
       - Replace a Tableau report with strict polish: Dash + custom CSS, or Panel
       - Embedded in existing Django/Flask service: match the host
       - API-first with multiple UI consumers (incl. mobile): FastAPI
       - Pure-Python team that hates HTML: NiceGUI, Reflex
       - Need a desktop installer too: Flet
       - Quickest from notebook to shareable app: Panel
7. Honest limits — where each framework hits a ceiling
```

## 13. Out of scope

- Authentication beyond the Flask-Login stub (the Flask showcase) — no real users, no SSO, no RBAC.
- Persistence beyond the parquet cache — no Postgres, no migrations (except the trivial Django ones).
- Real-time tick updates — all dashboards are filter-driven; "Filter-driven only" was approved during brainstorming as the fairest parity baseline.
- Mobile responsiveness — desktop browser at 1280px+ only.
- Cloud deployment — the project is local-first; deployment notes appear in the README per-framework but no Dockerfiles or CI deploy.
- Anvil — explicitly excluded (hosted-only).

## 14. Open questions for implementation

These do not block writing the implementation plan; they are flagged for the implementer to decide reasonably:

- **Hot-reload behavior column** in the README comparison: whether to measure it with a script or describe it qualitatively. Default: qualitative description per framework.
- **Flet system tray on non-Windows**: macOS/Linux behavior. Default: feature-flag it on Windows only, mention the limitation in the README.
- **`uv` not installed**: should the README provide a pip-only fallback? Default: yes, one-line note per app.
