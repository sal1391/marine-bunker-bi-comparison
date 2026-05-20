"""FastAPI implementation of the Bunker Margin Monitor.

Three FastAPI-specific showcases on top of the 9-feature baseline:

1. OpenAPI / Swagger UI auto-rendered at ``/docs`` — every endpoint has typed
   query params + response_model annotations so the schema is real.
2. Pydantic models for filters, KPIs, table rows, and the aggregate response.
3. ``asyncio.gather`` + ``asyncio.to_thread`` parallelism in
   ``/api/dashboard`` — computes KPIs + 3 figures concurrently.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from bunker_shared.style import register_template

from .routers import api as api_router
from .routers import dashboard as dashboard_router
from .routers import dashboard_aggregate as dashboard_aggregate_router
from .routers import exports as exports_router


def create_app() -> FastAPI:
    """Application factory — registers the Plotly template, mounts static
    assets, and includes every router."""
    register_template()

    app = FastAPI(
        title="Bunker Margin Monitor — FastAPI",
        description=(
            "Marine bunker-fuel margin dashboard. Same 9 features as the "
            "Dash/Django/Flask siblings, with three FastAPI showcases: "
            "OpenAPI docs, Pydantic models, and asyncio.gather parallelism."
        ),
        version="0.1.0",
    )

    app.mount("/static", StaticFiles(directory="static"), name="static")

    app.include_router(dashboard_router.router)
    app.include_router(api_router.router)
    app.include_router(dashboard_aggregate_router.router)
    app.include_router(exports_router.router)

    return app
