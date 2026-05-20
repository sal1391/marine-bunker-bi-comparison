"""Panel entrypoint — bound to port 8007.

Run via:
    python app.py
or:
    python -m uv run python app.py

Honors ``BUNKER_PARITY_MODE=1`` — disables Panel's tornado autoreloader so
the parity test harness can cleanly terminate the subprocess.

The /parity/export endpoint is registered as a Tornado ``extra_patterns``
handler on Panel's underlying tornado server.
"""
from __future__ import annotations

import os

import panel as pn

# Tabulator extension must be loaded for pn.widgets.Tabulator to render
pn.extension("tabulator")

from bunker_panel.main import ParityHandler, build_dashboard  # noqa: E402


if __name__ == "__main__":
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    pn.serve(
        {"/": build_dashboard},
        port=8007,
        address="127.0.0.1",
        extra_patterns=[(r"/parity/export", ParityHandler)],
        show=False,
        autoreload=not parity,
        title="Bunker — Panel",
    )
