# Plan 8 — Flet App (Final)

**Goal:** `apps/flet_app/` (port 8008 for web mode) — Flutter widgets via Flet, showing the "deploy as desktop OR web" story.

## Tech stack

- Flet (Flutter widgets via Python; runs as desktop window or web app)
- **NOT Plotly** — uses Flet's native `ft.LineChart`, `ft.BarChart` (deliberately evaluates Flet's native chart story)
- `bunker-shared` editable install

## Showcase extras (Flet-specific)

1. **Same code runs as desktop window AND web app.** `ft.app(target=main, view=ft.AppView.FLET_APP)` opens a native window; `ft.app(target=main, port=8008, view=ft.AppView.WEB_BROWSER)` runs the same code in a browser. README documents both (and links to screenshots if available).
2. **Native Flutter scrolling and animations on KPI cards.** Use `ft.AnimatedContainer` or `ft.AnimatedSwitcher` for the KPI value transitions when filters change.
3. **System tray icon (Windows only, desktop mode only).** A small icon in the taskbar showing the current Total Margin value. Use `ft.TrayIcon` if available; if not, document the limitation and skip gracefully.

## Charts

Flet's native charts:
- `ft.LineChart` with multiple `ft.LineChartData` series (one per port)
- `ft.BarChart` with `ft.BarChartGroup` (grade groups × segment bars)
- Heatmap: Flet doesn't have one — render as a `ft.GridView` of colored `ft.Container`s

## Parity endpoint

Flet's web mode runs a uvicorn-based server. To expose `/parity/export`:
- Run a Flask/FastAPI sidecar on port 8088 (`apps/flet_app/parity_sidecar.py`) that just exposes `/parity/export`
- Register parity test against port 8088
- The user-facing Flet UI stays on port 8008; the sidecar serves the harness

This is the cleanest approach because Flet's underlying server isn't trivially extensible. Document the choice.

## Acceptance

1. `./scripts/run.ps1 flet` launches Flet in web mode on port 8008.
2. Parity test 9/9 (with 8 framework apps + baseline; sidecar on 8088 is fine).
3. Desktop-mode entry point documented (and verified to at least call `ft.app(view=ft.AppView.FLET_APP)` without crashing in a headless environment may not be possible — note that as a known limitation).
