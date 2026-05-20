"""Top-level URL routing."""
from __future__ import annotations

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("bunker_dashboard.urls")),
]
