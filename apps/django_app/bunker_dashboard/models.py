"""Transaction model — mirrors the shared dataframe schema.

Populated from `bunker_shared.data.get_data()` on first boot via `app.py`.
The parity endpoint does NOT read from this table — it reads the dataframe
directly so byte-identical CSV output is guaranteed across apps.
"""
from __future__ import annotations

from django.db import models


class Transaction(models.Model):
    date = models.DateField(db_index=True)
    port = models.CharField(max_length=32, db_index=True)
    grade = models.CharField(max_length=16, db_index=True)
    volume_mt = models.FloatField()
    index_price = models.FloatField()
    sell_price = models.FloatField()
    cost = models.FloatField()
    customer_segment = models.CharField(max_length=32, db_index=True)
    margin_per_mt = models.FloatField()
    total_margin = models.FloatField()

    class Meta:
        ordering = ["date", "port", "grade"]
        indexes = [
            models.Index(fields=["date", "port"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - admin display only
        return f"{self.date} {self.port} {self.grade} {self.volume_mt:,.0f}MT"
