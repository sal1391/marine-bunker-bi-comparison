"""Reflex configuration for the Bunker Margin Monitor.

These ports apply in dev mode. The Vite + React-Router frontend binds to
``frontend_port`` (8005) and the Starlette backend (events + the parity
export route) to ``backend_port`` (8505). ``BUNKER_PARITY_MODE=1`` switches
the entrypoint into ``--env prod`` which collapses both onto a single port
(8005) since prod requires a unified static export — see ``app.py``.
"""
import reflex as rx

config = rx.Config(
    app_name="bunker_reflex",
    frontend_port=8005,
    backend_port=8505,
    # Disable telemetry to avoid network noise during tests
    telemetry_enabled=False,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ],
)
