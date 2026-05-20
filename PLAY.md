# How to Play With Each App

Same dashboard, 8 different Python frameworks. Run any one, open the URL, click around.

---

## First-time setup (do this ONCE)

Open **PowerShell** in this folder and run:

```powershell
# Install uv (the Python package manager this project uses)
irm https://astral.sh/uv/install.ps1 | iex

# Close PowerShell and reopen it so PATH picks up uv
```

That's it. Every app handles its own dependencies on first run.

---

## Running an app

In PowerShell, from this folder, run **one** of these:

| App | Command | Open in browser |
|-----|---------|-----------------|
| 1. **Django** | `./scripts/run.ps1 django` | http://localhost:8001 |
| 2. **Flask** | `./scripts/run.ps1 flask` | http://localhost:8002 |
| 3. **FastAPI** | `./scripts/run.ps1 fastapi` | http://localhost:8003 |
| 4. **NiceGUI** | `./scripts/run.ps1 nicegui` | http://localhost:8004 |
| 5. **Reflex** | `./scripts/run.ps1 reflex` | http://localhost:8005 |
| 6. **Dash** | `./scripts/run.ps1 dash` | http://localhost:8006 |
| 7. **Panel** | `./scripts/run.ps1 panel` | http://localhost:8007 |
| 8. **Flet** | `./scripts/run.ps1 flet` | http://localhost:8008 |

**To stop the app:** press `Ctrl+C` in the PowerShell window.

The **first time** you run an app it'll spend 30s–2min downloading that framework's dependencies into its own little `.venv` folder. After that, it boots in a few seconds.

**Reflex is the slow one** — its first run compiles a Next.js bundle (2–5 min). After that, it's fast.

---

## What's special about each one

Every app shows the same Bloomberg-style "Bunker Margin Monitor" dashboard with the same data (KPIs, time series, bar chart, heatmap, transactions table, CSV export). The differences are in the **framework**:

### 1. Django — `http://localhost:8001`
The "batteries included" classic. Click **`/admin/`** at the top to see the **Django admin** auto-built for the 5000 transactions. Login: `admin` / `admin`.

### 2. Flask — `http://localhost:8002`
The "minimal + extensions" pattern. Watch the **scrolling headlines** at the top — that's a live Server-Sent Events stream. Click **Settings** in the top nav to see the Flask-Login flow (login: `admin` / `admin`).

### 3. FastAPI — `http://localhost:8003`
The "API first" approach. Open **`/docs`** to see the auto-generated **Swagger UI** — every dashboard endpoint is also a public typed API. The dashboard literally consumes its own API.

### 4. NiceGUI — `http://localhost:8004`
Pure Python, **zero HTML written**. Click a **cell in the heatmap** — every chart and the table re-filters to that port × grade. Click any **transaction row** to pop a detail dialog.

### 5. Reflex — `http://localhost:8005`
"React, but in Python." Try the deep-link URLs:
- `http://localhost:8005/port/Singapore`
- `http://localhost:8005/grade/VLSFO`

There's also a **CSV upload** button — drop in any CSV with matching columns and it merges into the view.

### 6. Dash — `http://localhost:8006`
Plotly's batteries-included framework. **Click a bar** in the "Margin by Grade × Segment" chart — every other chart and the table cross-filters to that grade+segment. Click the same bar again to clear. Change the date filter and watch the **"Loading…"** badge appear over the heatmap (it's a background callback).

### 7. Panel — `http://localhost:8007`
HoloViz / Bokeh-based. **Drag-select a region on the time series chart** with the box-select tool (the dashed rectangle icon in the toolbar) — the transactions table filters to just those dates. The same code also runs in a Jupyter notebook (`apps/panel_app/notebook_demo.ipynb`).

### 8. Flet — `http://localhost:8008`
Flutter widgets, in Python. The **KPI numbers fade-animate** when you change filters. You can also run this as a **native desktop window** instead of in the browser:

```powershell
cd apps/flet_app
python -m uv run python app.py --mode desktop
```

---

## Comparing them side-by-side

Each app binds to a different port, so **you can run multiple at once** in different PowerShell windows and have them open in different browser tabs. That's the whole point of this project.

To see the comparison report:

```powershell
# Just print the comparison table:
python -m uv run python scripts/measure.py
```

---

## Troubleshooting

**"uv : The term 'uv' is not recognized"**
You skipped the first-time setup. Run `irm https://astral.sh/uv/install.ps1 | iex` and reopen PowerShell.

**"python : The term 'python' is not recognized"**
Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/) — make sure to check "Add Python to PATH" during install.

**"Port 8001 (or whatever) is already in use"**
You already have an app running on that port from a previous session. Find the PowerShell window running it and `Ctrl+C`, or restart your computer if you can't find it.

**The first run of an app is taking forever**
That's normal — it's downloading the framework. Reflex specifically can take 2–5 minutes the very first time. Subsequent runs are fast.

**An app crashes on first launch with a Python error**
Run `python -m uv sync` from inside that app's directory (e.g. `cd apps/dash_app; python -m uv sync`) and try again. If it still fails, paste the error.

---

## Where to look in the code

If you want to compare HOW each framework solves the same problem, the equivalent files are:

| Concept | Dash | Django | Flask | FastAPI | NiceGUI | Reflex | Panel | Flet |
|---------|------|--------|-------|---------|---------|--------|-------|------|
| Entry point | `app.py` | `app.py` | `app.py` | `app.py` | `app.py` | `app.py` | `app.py` | `app.py` |
| Chart code | `bunker_dash/components/charts.py` | `bunker_dashboard/chart_builders.py` | `bunker_flask/chart_builders.py` | `bunker_fastapi/chart_builders.py` (or routers/) | `bunker_nicegui/main.py` | `bunker_reflex/bunker_reflex.py` | `bunker_panel/charts.py` | `bunker_flet/charts.py` |
| Data layer (shared) | `shared/bunker_shared/data.py` for ALL apps | | | | | | | |

The data and the visual style come from `shared/bunker_shared/` — **all 8 apps render the exact same numbers**.
