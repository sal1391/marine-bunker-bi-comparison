"""AppConfig — registers the Plotly template on app startup."""
from __future__ import annotations

from django.apps import AppConfig


class BunkerDashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "bunker_dashboard"

    def ready(self) -> None:
        # Register the shared Plotly template once at startup so figure JSON
        # references "bunker" by name.
        from bunker_shared.style import register_template

        register_template()
