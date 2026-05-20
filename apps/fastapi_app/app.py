"""FastAPI entrypoint — bound to port 8003.

Run via:
    python app.py
or:
    python -m uv run python app.py

Honors ``BUNKER_PARITY_MODE=1`` so the parity test harness can cleanly
terminate the subprocess (no reloader child to leak).
"""
from __future__ import annotations

import os

import uvicorn

from bunker_fastapi import create_app

app = create_app()


if __name__ == "__main__":
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    # We pass ``app`` as an object (not the "app:app" import string) and force
    # ``reload=False`` — uvicorn's reloader requires the string form, and we
    # don't need hot-reload for either dev demos or the parity harness.
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8003,
        reload=False,
        log_level="warning" if parity else "info",
    )
