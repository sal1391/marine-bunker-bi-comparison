"""NiceGUI entrypoint — bound to port 8004.

Run via:
    python app.py
or:
    python -m uv run python app.py

Honors ``BUNKER_PARITY_MODE=1`` — disables NiceGUI's uvicorn auto-reloader
so the parity test harness can cleanly terminate the subprocess.

NOTE on the pytest env var workaround: NiceGUI 3.x detects ``PYTEST_CURRENT_TEST``
in the environment and switches into "screen test" mode (overriding the port,
disabling reload, etc.). The repo-wide parity-test harness inherits its env
into the subprocess, so we strip every ``PYTEST_*`` variable *before* importing
NiceGUI so the dashboard subprocess looks like a normal app launch.
"""
from __future__ import annotations

import os

# Must happen BEFORE the first ``from nicegui import ...`` — see module docstring.
for _k in list(os.environ):
    if _k.startswith("PYTEST_"):
        os.environ.pop(_k, None)

from nicegui import ui  # noqa: E402

from bunker_nicegui.main import build_ui  # noqa: E402
from bunker_nicegui.parity import register as register_parity_routes  # noqa: E402


# Mount the /parity/export route on NiceGUI's underlying FastAPI app
register_parity_routes()

# Register the dashboard as the root page (uses ``@ui.page("/")`` under the
# hood so per-session state is isolated and NiceGUI's pytest guard is happy).
build_ui()


if __name__ == "__main__":
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    ui.run(
        host="127.0.0.1",
        port=8004,
        title="Bunker — NiceGUI",
        reload=not parity,
        show=False,
        show_welcome_message=not parity,
        uvicorn_logging_level="warning" if parity else "info",
    )
