"""Django admin registration for the Transaction model."""
from __future__ import annotations

from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "date", "port", "grade", "customer_segment",
        "volume_mt", "margin_per_mt", "total_margin",
    )
    list_filter = ("port", "grade", "customer_segment")
    search_fields = ("port", "grade", "customer_segment")
    date_hierarchy = "date"
    list_per_page = 50
    ordering = ("-date", "port", "grade")
