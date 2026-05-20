"""Flet entrypoint — port 8008 (web mode) by default.

Showcase #1 of this app is "desktop + web from the same code". The default
``run.ps1 flet`` path boots in web mode so the parity harness can reach the
sidecar; pass ``--mode desktop`` to open a native Flutter window instead.

Honors ``BUNKER_PARITY_MODE=1`` — when set, the parity sidecar (Flask on
:8088) is launched as a child process. The harness hits the sidecar URL,
not the Flet WebSocket port, because Flet's transport isn't trivially
extensible with arbitrary HTTP routes.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import flet as ft

from bunker_flet.main import main


def _parse_mode(argv: list[str]) -> str:
    """Pluck ``--mode <web|desktop>`` from sys.argv. Defaults to ``web``."""
    if "--mode" in argv:
        idx = argv.index("--mode")
        if idx + 1 < len(argv):
            val = argv[idx + 1].lower()
            if val in {"web", "desktop"}:
                return val
    return "web"


def _start_parity_sidecar() -> subprocess.Popen:
    """Launch the Flask sidecar in a child process on port 8088."""
    sidecar_path = Path(__file__).parent / "parity_sidecar.py"
    return subprocess.Popen(
        [sys.executable, str(sidecar_path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


if __name__ == "__main__":
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    mode = _parse_mode(sys.argv)

    # The sidecar runs whenever we're in web mode (so /parity/export works
    # for both human curl-based debugging and the automated harness).
    # In desktop mode we skip it unless explicitly running parity tests.
    sidecar: subprocess.Popen | None = None
    if parity or mode == "web":
        sidecar = _start_parity_sidecar()

    try:
        if mode == "desktop":
            ft.run(main, view=ft.AppView.FLET_APP)
        else:
            ft.run(main, port=8008, view=ft.AppView.WEB_BROWSER)
    finally:
        if sidecar is not None:
            sidecar.terminate()
            try:
                sidecar.wait(timeout=5)
            except subprocess.TimeoutExpired:
                sidecar.kill()
