# Plan 5 — NiceGUI App

**Goal:** `apps/nicegui_app/` (port 8004) — pure-Python UI demonstrating NiceGUI's "no HTML required" story.

## Tech stack

- NiceGUI (Tailwind + Quasar + Vue under the hood, but Python-only at the developer surface)
- Plotly via `ui.plotly` (NiceGUI's native Plotly binding)
- `bunker-shared` editable install

## Showcase extras (NiceGUI-specific)

1. **Full UI in pure Python — zero hand-written HTML.** No Jinja templates, no `.html` files. Everything is `ui.row()`, `ui.label()`, `ui.dropdown()`, `ui.plotly()`, etc. Most distinctive demo of the framework.
2. **Cross-filter interaction**: clicking a row in the heatmap (port × grade) updates the time series and transactions table in place without a visible network roundtrip. Use NiceGUI's reactive bindings.
3. **`ui.dialog` "Drill into transaction"** modal triggered by clicking any row in the transactions table. Shows the full row detail.

## Acceptance

1. Port 8004. `./scripts/run.ps1 nicegui` works.
2. `tests/test_parity.py` shows 6 passed.
3. No `.html` files anywhere in `apps/nicegui_app/`.
