# Plan 3 — Flask App

**Goal:** A complete Flask dashboard at `apps/flask_app/` (port 8002) rendering the Bunker Margin Monitor with all 9 baseline features plus 3 Flask-native showcase extras, registered in the parity harness.

## Tech stack

- Flask 3.x + Jinja2 + Plotly.js (CDN) for client-side chart mounts
- `bunker-shared` editable install
- No database — synthetic data lives in pandas; the app is stateless beyond Flask's session

## Showcase extras (Flask-specific)

1. **Blueprints** — split into `views/` (page renders), `api/` (JSON figure endpoints), `exports/` (CSV). Demonstrates how Flask scales structurally past a single file.
2. **Flask-Login stub** on `/settings/` — a single protected page demonstrating the "Flask + N extensions" pattern. Allow trivial login (user=`admin` / pass=`admin`).
3. **Server-Sent Events** at `/stream/headlines` pushing hard-coded fake market headlines (rotated every 3-5 sec) into a marquee strip above the sub-nav.

## Required endpoints

- `/` — main dashboard
- `/api/figure/timeseries` — JSON Plotly figure for time-series chart
- `/api/figure/grade-segment` — JSON Plotly figure for bar
- `/api/figure/heatmap` — JSON Plotly figure for heatmap
- `/api/kpis` — JSON KPI dict (consumed via HTMX to swap into the KPI strip)
- `/api/table` — HTMX HTML partial for the transactions table
- `/export.csv` — CSV download
- `/parity/export` — parity harness endpoint (same query-param contract as Dash/Django)
- `/stream/headlines` — SSE stream (Showcase 3)
- `/settings/` — login-protected page (Showcase 2)
- `/login`, `/logout`

## Acceptance

1. `./scripts/run.ps1 flask` launches at http://localhost:8002
2. `python -m uv run pytest tests/test_parity.py -v` passes (now 4/4: baseline + Dash + Django + Flask)
3. Full suite green
4. measure.py includes Flask row
