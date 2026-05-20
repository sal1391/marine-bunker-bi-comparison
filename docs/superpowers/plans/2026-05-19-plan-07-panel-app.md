# Plan 7 — Panel App

**Goal:** `apps/panel_app/` (port 8007) — HoloViz/Bokeh-based dashboard showing the notebook→app continuity story.

## Tech stack

- Panel (HoloViz) + HoloViews + Bokeh
- **NOT Plotly** — deliberately uses Panel's native HoloViews+Bokeh idiom to evaluate the HoloViz stack
- `bunker-shared` editable install

## Showcase extras (Panel-specific)

1. **`@pn.depends` reactive bindings**: each chart is wired to filter widgets with 3-line declarations. The most direct demo of Panel's reactive philosophy.
2. **HoloViews box-select tool** on the time series chart that filters the transactions table.
3. **Same module runs in Jupyter**: `pn.serve(notebook=True)` from inside Jupyter renders the same dashboard. Include a notebook in the app dir (`notebook_demo.ipynb`) that imports the module and serves it inline. The README highlights "notebook→app continuity."

## Charts

Use HoloViews (`hv.Curve`, `hv.Bars`, `hv.HeatMap`) rendered via Bokeh. Panel's `pn.pane.HoloViews` mounts them in the layout.

## Parity endpoint

Panel/Bokeh's underlying server is Tornado, not FastAPI. To add a parity endpoint:
- Mount a separate handler via `pn.serve(...)`'s `extra_patterns` argument, OR
- Add a Tornado `RequestHandler` and wire it into the Bokeh server's `_application`

If the integration is awkward, fall back to a Flask sidecar on port 8077 (`apps/panel_app/parity_sidecar.py`) running `bunker_shared.filter_data(...).to_csv()` and register parity against 8077. Document the choice.

## Acceptance

1. Port 8007. `./scripts/run.ps1 panel` works.
2. Parity test 8/8 (regardless of which port the parity endpoint actually serves from).
3. Notebook demo present and importable.
