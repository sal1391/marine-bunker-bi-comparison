# Plan 4 — FastAPI App

**Goal:** `apps/fastapi_app/` (port 8003) with 9 baseline features + 3 FastAPI showcase extras, registered in parity harness.

## Tech stack

- FastAPI + Starlette + Pydantic + Uvicorn
- Jinja2Templates + HTMX for the frontend (FastAPI serves both)
- Plotly.js via CDN
- `bunker-shared` editable install

## Showcase extras

1. **Full OpenAPI / Swagger UI at `/docs`** — every filter and aggregation is a typed JSON endpoint with Pydantic request/response models. The dashboard literally consumes its own public API via HTMX.
2. **Pydantic models** for filter params (FilterQuery) and KPI response (KPIResponse). All endpoints validate via Pydantic; type errors are exposed in OpenAPI.
3. **`asyncio.gather`** parallelism — the dashboard endpoint that aggregates KPIs + 3 chart figures fires them concurrently with `asyncio.gather`, returning all 4 in one shot. (Pandas itself is sync; wrap each call in `asyncio.to_thread` for true parallelism.)

## Acceptance

1. Port 8003. `./scripts/run.ps1 fastapi` works.
2. `tests/test_parity.py` shows 5 passed (baseline + Dash + Django + Flask + FastAPI).
3. `/docs` renders a usable Swagger UI exposing every endpoint with Pydantic schemas.
