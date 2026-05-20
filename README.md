# Marine Bunker Fuel Margin Monitor — 8 Python Frameworks

The **same dashboard** built **eight times** in eight different Python web frameworks, so you can compare them side-by-side.

It's a fake marine fuel trading desk dashboard — KPIs, charts, a transactions table, CSV export. Bloomberg-style look. Every app reads the same synthetic 5000-row dataset and renders the same numbers. The differences are entirely in how each framework gets you there.

---

## Run it

### Step 1 — one-time setup

Open **PowerShell** in this folder and run:

```powershell
irm https://astral.sh/uv/install.ps1 | iex
```

Close PowerShell and reopen it. (That installs **uv**, the package manager this project uses. The very first app you run will spend a minute or two downloading that framework's dependencies — after that, booting is fast.)

### Step 2 — pick an app, run it, open the URL

In PowerShell, from this folder:

```powershell
./scripts/run.ps1 dash       # then open http://localhost:8006
./scripts/run.ps1 django     # then open http://localhost:8001
./scripts/run.ps1 flask      # then open http://localhost:8002
./scripts/run.ps1 fastapi    # then open http://localhost:8003
./scripts/run.ps1 nicegui    # then open http://localhost:8004
./scripts/run.ps1 reflex     # then open http://localhost:8005
./scripts/run.ps1 panel      # then open http://localhost:8007
./scripts/run.ps1 flet       # then open http://localhost:8008
```

**Stop an app:** `Ctrl+C` in the PowerShell window.

**Run multiple at once:** open separate PowerShell windows, run a different app in each, open them in different browser tabs. They use different ports so they don't fight.

> Each app's first launch downloads its framework into its own `.venv` (30 sec – 2 min). After that, restarts are fast.
> **Reflex** is the slow one — its first launch compiles a Next.js bundle (~2 min). After that, also fast.

---

## What to click in each one

All 8 dashboards look the same on the surface. Each has **one or two things only it does well** — click those to feel the difference.

### Dash — http://localhost:8006
**Click a bar** in the *Margin by Grade × Segment* chart. Every other chart and the transactions table cross-filters to that specific grade + segment. Click the same bar again to clear. When you change the date range, watch the orange **"Loading…"** badge appear over the heatmap — that's a background callback running on a worker process.

### Django — http://localhost:8001
Go to **http://localhost:8001/admin/** for the auto-generated Django admin. Login is `admin` / `admin`. All 5000 transactions are right there with filter/sort/search — that admin UI is what Django gave you for free.

### Flask — http://localhost:8002
Watch the **scrolling headlines** above the navigation — that's a live Server-Sent Events stream. Click **Settings** in the top nav to see the Flask-Login flow (login `admin` / `admin`).

### FastAPI — http://localhost:8003
Open **http://localhost:8003/docs** for the auto-generated Swagger UI. Every dashboard endpoint is also a typed public API. The dashboard itself literally consumes its own API to render.

### NiceGUI — http://localhost:8004
There's **zero hand-written HTML** in this app — the entire UI is built with Python widgets. Click any **cell in the heatmap** — every chart and the table re-filters to that port × grade. Click any **row in the transactions table** to pop a detail dialog.

### Reflex — http://localhost:8005
Try these deep-link URLs:
- http://localhost:8005/port/Singapore
- http://localhost:8005/grade/VLSFO

There's also a **CSV upload** button in the filter rail — drop in any CSV with matching columns and it merges into your session view.

### Panel — http://localhost:8007
On the time series chart, use the **box-select tool** in the toolbar (the dashed-rectangle icon, top-right of the chart). Drag-select a region — the transactions table filters to just those dates. The same dashboard code also runs inside Jupyter (`apps/panel_app/notebook_demo.ipynb`).

### Flet — http://localhost:8008
Change a filter and watch the **KPI numbers fade-animate** to their new values. You can also run this app as a **native desktop window** instead of in your browser:

```powershell
cd apps/flet_app
python -m uv run python app.py --mode desktop
```

---

## How the frameworks compare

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

LOC counts non-blank, non-comment Python lines. Deps are direct ones in each app's `pyproject.toml`.
Regenerate any time with `python -m uv run python scripts/measure.py --write`.

### Which one would you actually pick?

| If you want… | Pick |
|---|---|
| The simplest BI dashboard for non-developers | **Dash** or **Panel** |
| To replace a Tableau report with strict polish | **Dash** + custom CSS, or **Panel** |
| To embed inside an existing Django or Flask service | match whatever you already use |
| An API-first dashboard with multiple UI consumers | **FastAPI** |
| To write zero HTML / JavaScript | **NiceGUI** or **Reflex** |
| To also ship a desktop installer | **Flet** |
| To go from a Jupyter notebook to a shareable app fast | **Panel** |

---

## Troubleshooting

**"uv : The term 'uv' is not recognized"**
You skipped the one-time setup. Run `irm https://astral.sh/uv/install.ps1 | iex`, close PowerShell, reopen it.

**"python : The term 'python' is not recognized"**
Install Python 3.11 or newer from [python.org/downloads](https://www.python.org/downloads/). On the install screen check **"Add Python to PATH"**.

**"Port 8001 is already in use"** (or any other port)
You already have an app running on that port from a previous PowerShell window. Find it and `Ctrl+C`. If you can't find it, restart your computer.

**An app crashes on first launch**
Try forcing a fresh dependency sync. From this folder:
```powershell
cd apps/dash_app           # or whichever app
python -m uv sync
python -m uv run python app.py
```
If it still fails, paste the error.

**Verify every app actually boots**
Run:
```powershell
python -m uv run python scripts/smoke_all.py
```
That script boots each app in turn, hits its homepage, and reports OK or FAIL for all 8.

---

## What's where

```
apps/<framework>_app/                ← one runnable dashboard per framework
shared/bunker_shared/                ← the synthetic data + Bloomberg-style palette every app imports
scripts/run.ps1                      ← the runner you use
scripts/measure.py                   ← regenerates the comparison table above
scripts/smoke_all.py                 ← boots every app and verifies HTTP 200
tests/                               ← parity tests proving all 8 apps produce identical CSV
docs/superpowers/specs/              ← original design spec
docs/superpowers/plans/              ← implementation plan per framework
```

---

## A note on Anvil

The user asked for 8 frameworks. There's a 9th popular Python web framework called **Anvil** that was deliberately excluded — Anvil requires their hosted platform and can't be built as a local file-based project alongside these. The other 8 frameworks all run locally.
