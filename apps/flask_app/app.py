"""Flask entrypoint — bound to port 8002.

Run via:
    python app.py
or:
    python -m uv run python app.py

Honors ``BUNKER_PARITY_MODE=1`` — disables debug and the auto-reloader so the
parity test harness can cleanly terminate the subprocess. ``threaded=True``
keeps the SSE ``/stream/headlines`` connection from blocking other requests.
"""
from __future__ import annotations

import os

from bunker_flask import create_app


app = create_app()


if __name__ == "__main__":
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    app.run(
        host="127.0.0.1",
        port=8002,
        debug=not parity,
        use_reloader=not parity,
        threaded=True,
    )
