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
| Framework | LOC | Direct deps | Cold start | App dir |
|-----------|-----|-------------|------------|---------|
| Dash | 606 | 7 | — | `apps/dash_app/` |
| Django | 577 | 5 | — | `apps/django_app/` |
| FastAPI | 620 | 8 | — | `apps/fastapi_app/` |
| Flask | 437 | 5 | — | `apps/flask_app/` |
| Flet | 1109 | 7 | — | `apps/flet_app/` |
| NiceGUI | 682 | 4 | — | `apps/nicegui_app/` |
| Panel | 700 | 6 | — | `apps/panel_app/` |
| Reflex | 1180 | 3 | — | `apps/reflex_app/` |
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

### Reflex (port 8005)
- **Showcase features:** declarative `rx.State` with cached `@rx.var` computed properties (filtered DataFrame, KPIs, recharts data are all reactive); dynamic routing — `/port/[port]` and `/grade/[grade]` pre-filter the dashboard; `rx.upload` widget that parses a CSV and merges its rows into the in-memory view for the session.
- **Run:** `./scripts/run.ps1 reflex`
- **Ports.** Dev mode binds the frontend (Vite/React-Router) on `:8005` and a Starlette backend on `:8505`. The parity-test harness sets `BUNKER_PARITY_MODE=1` which switches Reflex into `--env prod` (statically-exported SPA served from the Python backend) on a single port (8005), so the parity-export URL lives at `http://localhost:8005/parity/export` in that mode.
- **First-boot cost.** `reflex init` writes a Next.js-style project into `apps/reflex_app/.web/` and pulls Node packages on first run (~2 min). Subsequent boots are ~5 s.
- **Opinion:** _(to be filled in as the project progresses)_

### Flet (port 8008)
- **Showcase features:**
  1. **Same code, two runtimes.** `apps/flet_app/app.py` accepts `--mode web` (default — binds `http://localhost:8008`) and `--mode desktop` (opens a native Flutter window via `ft.AppView.FLET_APP`, no browser needed). The dashboard is rendered through Flet/Flutter widgets in both cases.
  2. **Native Flutter animations on KPI cards.** Each KPI value lives inside an `ft.AnimatedSwitcher` with `FADE` transition. When a filter mutates and the value changes, the new number cross-fades in instead of swapping instantly.
  3. **System tray icon — deferred.** Flet 0.85 does not expose a stable `TrayIcon` control on Windows. The hook is wired in `bunker_flet/tray.py` and degrades gracefully (no crash, no log noise) when the symbol is missing. Planned for a future Flet release.
- **Run:** `./scripts/run.ps1 flet`  (web mode). For desktop: `python app.py --mode desktop` from inside `apps/flet_app/` (requires `flet-desktop` which `flet` pulls in lazily on first desktop launch).
- **Parity sidecar.** Flet's WebSocket transport isn't trivially extensible with arbitrary HTTP routes, so `app.py` spawns a tiny Flask sibling process on **port 8088** that serves `/parity/export`. The parity-test harness hits the sidecar, not Flet's `:8008`. Both processes are killed cleanly on exit via psutil's process-tree walk (see `tests/test_parity.py`).
- **Charts.** Pulled from the separate `flet-charts` package (the in-tree charts were extracted from `flet` itself in 0.80+). Uses `LineChart` (one series per port, ~60-point downsample), `BarChart` (grade groups × segment rods), and a custom `Container`-grid heatmap because there's no native heatmap widget.
- **Opinion:** _(to be filled in as the project progresses)_

### Django, Flask, FastAPI, NiceGUI, Panel
_(All scaffolded — see per-framework sections above or `docs/superpowers/plans/`.)_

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
