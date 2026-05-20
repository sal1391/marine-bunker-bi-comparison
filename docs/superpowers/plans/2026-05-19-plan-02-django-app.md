# Plan 2 — Django App

> **For agentic workers:** Execute as a single comprehensive implementation. Plan 1 established the foundation; this plan replicates the Dash baseline + showcase pattern in Django.

**Goal:** A complete Django dashboard at `apps/django_app/` rendering the Bloomberg-style Bunker Margin Monitor with all 9 baseline features plus 3 Django-native showcase extras, registered in the parity test harness, picked up automatically by `scripts/measure.py`.

**Port:** 8001.

## Tech stack

- Django 5.x (LTS) + django-htmx for partial updates
- Plotly via server-rendered figure → `plotly.io.to_json` injected into a `<div id="...">` that Plotly.js mounts client-side from a CDN script tag
- SQLite at `apps/django_app/db.sqlite3` (gitignored) for admin/auth + the transactions model
- `bunker-shared` editable install

## Showcase extras (Django-specific)

1. **Django admin at `/admin/`** exposing the synthetic transactions for filter/sort/CSV-export — instant CRUD-ish UI for free. Synthetic data loaded into `Transaction` model on first migrate via a data migration.
2. **Class-based views** (`TemplateView` for the dashboard, `ListView` for the transactions table partial, `View` for CSV export) + Django Forms for the filter rail.
3. **`@cache_page(60)`** on the heatmap partial view; key includes filter querystring.

## Required endpoints

- `/` — main dashboard (full page render)
- `/partial/kpis?…` — HTMX partial returning the KPI strip
- `/partial/timeseries?…` — HTMX partial returning the time-series chart `<div>` + Plotly script
- `/partial/grade-segment?…` — same for bar chart
- `/partial/heatmap?…` — same for heatmap (cached)
- `/partial/table?…` — same for transactions table
- `/export.csv?…` — CSV download endpoint
- `/parity/export?…` — same as `/export.csv` but accepting the parity test harness's `ports=` / `grades=` / `segments=` / `start=` / `end=` params (it can simply share an implementation with `/export.csv` if the param names align)
- `/admin/` — Django admin

## Parity test integration

Once the app boots, register in `tests/test_parity.py`:

```python
APPS_UNDER_TEST = {
    "dash": {"dir": "apps/dash_app", "port": 8006, "path": "/parity/export"},
    "django": {"dir": "apps/django_app", "port": 8001, "path": "/parity/export"},
}
```

Then `python -m uv run pytest tests/test_parity.py -v` must pass for Django too — meaning Django's CSV output is byte-identical to Dash's for the same filter set.

The app entrypoint at `apps/django_app/app.py` must launch the Django dev server when run directly (`python app.py`) on port 8001, honoring `BUNKER_PARITY_MODE` env var to disable autoreload/debug for the parity harness. Use `os.execv` or `django.core.management.execute_from_command_line(["manage.py", "runserver", "8001", "--noreload"])`.

## Style fidelity

All visual elements MUST match Plan 1's locked palette and typography:
- Black header band with orange #fa5300 bottom border
- "Bunker" wordmark (Georgia 900) + "Margin Monitor" caps label
- Live clock (client-side JS, ticks every 1s)
- Sub-nav with orange underline on active tab
- White bg, ink #0a0a0a text, accent #fa5300, up #0a8754, down #c5283d
- Tabular numerics on every number
- Hairline 1px dividers between cells

Import `shared/bunker_shared/assets/bunker.css` via `STATICFILES_DIRS` and `{% static %}`. Don't duplicate styling in the templates — use the CSS classes (`.bunker-header`, `.bunker-subnav`, `.bunker-filters`, `.bunker-kpis`, `.bunker-grid`, `.bunker-table`, `.bunker-export-btn`).

## Acceptance

1. `./scripts/run.ps1 django` launches the dashboard at http://localhost:8001
2. `python -m uv run pytest tests/test_parity.py -v` passes (Dash and Django agree on CSV)
3. `python -m uv run pytest` shows full suite green
4. `python -m uv run python scripts/measure.py --write` updates the README comparison table to include Django

## Tasks (compact)

1. Scaffold `apps/django_app/` with pyproject.toml, settings, manage.py, db (one commit)
2. Define `Transaction` model + data migration loading from `bunker_shared.data.get_data()` (one commit)
3. Wire URL routing, base template, header partial, filter form (one commit)
4. Implement KPI strip view + Plotly chart views (timeseries, bar, heatmap) — three or four commits
5. Implement transactions table view (paginated) + CSV export view + parity endpoint (one commit)
6. Add Django admin registration for `Transaction` (one commit)
7. Add `@cache_page` to heatmap view, demonstrate showcase (one commit)
8. Register in `tests/test_parity.py` and verify parity passes (one commit)
9. Run measure.py --write and verify README updates (one commit)

Each subagent implementing this plan should:
- Use `python -m uv` for all uv invocations
- Add only the minimum deps needed (django, django-htmx, plotly, bunker-shared)
- Honor `BUNKER_PARITY_MODE` env var by disabling debug + autoreload
- Test as it goes (programmatic boot checks, parity test at the end)
- Commit incrementally
