# Plan 6 — Reflex App

**Goal:** `apps/reflex_app/` (port 8005) — declarative reactive state demo using Reflex (formerly Pynecone).

## Tech stack

- Reflex (compiles Python state classes into React components)
- Recharts via `rx.recharts` (NOT Plotly — deliberately evaluates Reflex's native React-charts story)
- `bunker-shared` editable install

## Showcase extras

1. **Declarative reactive state**: a `rx.State` subclass with `rx.var` computed properties — `filtered_df`, `kpi_values`, `timeseries_data`, etc. — that auto-update when any filter var changes. Most distinctive demonstration of Reflex's mental model.
2. **Routing**: `/`, `/port/[port]`, `/grade/[grade]` deep-link pages (Reflex auto-routes).
3. **`rx.upload`** widget that lets a user drop a CSV of new transactions; they get merged into the in-memory view (no persistence).

## Charts

Use Reflex's native chart components (`rx.recharts.line_chart`, `rx.recharts.bar_chart`, `rx.recharts.heat_map` or a custom one). The Bloomberg color palette still applies — pass colors as props.

## Caveats

- Reflex's first run compiles a Next.js app under `apps/reflex_app/.web/` (slow — 2-5 min on first install). The parity test's 30s wait may be insufficient. Bump the wait OR run `reflex init` and `reflex compile` once before parity testing.
- `apps/reflex_app/.web/` directory should be gitignored.
- Reflex spawns a separate backend process and a frontend Next dev server. Port 8005 is for the user-facing port; backend uses 8000 by default unless configured.

## Parity endpoint

Reflex has an underlying FastAPI app accessible via `app.api`. Mount `/parity/export` there exactly like NiceGUI did. Returns CSV from `bunker_shared.filter_data(get_data(), ...)`.

## Acceptance

1. `./scripts/run.ps1 reflex` launches on port 8005.
2. Parity test 7/7.
3. Routes `/port/Singapore` etc. work.
4. CSV upload merges in-session.
