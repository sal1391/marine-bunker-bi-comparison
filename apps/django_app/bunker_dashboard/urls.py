"""URL routes for the dashboard app."""
from __future__ import annotations

from django.urls import path

from . import views


app_name = "bunker_dashboard"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("partial/kpis", views.kpis_partial, name="kpis_partial"),
    path("partial/timeseries", views.timeseries_partial, name="timeseries_partial"),
    path("partial/grade-segment", views.grade_segment_partial, name="grade_segment_partial"),
    path("partial/heatmap", views.heatmap_partial, name="heatmap_partial"),
    path("partial/table", views.TransactionsTablePartial.as_view(), name="table_partial"),
    path("export.csv", views.export_csv, name="export_csv"),
    path("parity/export", views.parity_export, name="parity_export"),
]
