"""Django entrypoint.

Run via:
    python app.py
or:
    python -m uv run python app.py

Honors `BUNKER_PARITY_MODE=1` — disables autoreload and debug so the parity
test harness can cleanly terminate the subprocess.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _bootstrap_db_and_data() -> None:
    """Run migrations, create the admin superuser, and seed Transaction rows.

    Idempotent: skips work that has already been done.
    """
    import django
    from django.core.management import execute_from_command_line

    execute_from_command_line(["manage.py", "migrate", "--noinput", "--verbosity", "0"])

    django.setup()
    from django.contrib.auth.models import User

    if not User.objects.filter(username="admin").exists():
        User.objects.create_superuser("admin", "admin@example.com", "admin")

    from bunker_dashboard.models import Transaction

    if Transaction.objects.count() == 0:
        from bunker_shared.data import get_data

        df = get_data()
        objs = [
            Transaction(
                date=row.date.date() if hasattr(row.date, "date") else row.date,
                port=str(row.port),
                grade=str(row.grade),
                volume_mt=float(row.volume_mt),
                index_price=float(row.index_price),
                sell_price=float(row.sell_price),
                cost=float(row.cost),
                customer_segment=str(row.customer_segment),
                margin_per_mt=float(row.margin_per_mt),
                total_margin=float(row.total_margin),
            )
            for row in df.itertuples(index=False)
        ]
        Transaction.objects.bulk_create(objs, batch_size=500)


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bunker_dj.settings")
    sys.path.insert(0, str(Path(__file__).parent))

    _bootstrap_db_and_data()

    from django.core.management import execute_from_command_line

    args = ["manage.py", "runserver", "8001"]
    if os.environ.get("BUNKER_PARITY_MODE") == "1":
        args.append("--noreload")
    execute_from_command_line(args)


if __name__ == "__main__":
    main()
