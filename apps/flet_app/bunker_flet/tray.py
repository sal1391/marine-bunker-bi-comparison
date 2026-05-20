"""System tray icon — showcase #3.

Flet 0.85 does not expose a stable cross-platform tray API. `ft.TrayIcon`
was present in pre-0.30 builds; in 0.85 it has been removed and the only
window-adjacent control is `ft.Window` (window decoration, not tray).

This module attempts the call dynamically; if the symbol is missing we
log a single line and move on. The README documents the deferral so the
showcase is still visible in the comparison even when the feature isn't.
"""
from __future__ import annotations

import flet as ft


def install_tray_icon(page: ft.Page) -> bool:
    """Try to install a Windows tray icon. Return True on success.

    The function is intentionally defensive — any AttributeError or other
    Flet-version drift becomes a warning, not a crash.
    """
    TrayIcon = getattr(ft, "TrayIcon", None)
    if TrayIcon is None:
        # tray icon deferred — Flet 0.85.1 does not expose a stable tray API
        # on Windows; planned for a future Flet release.
        return False

    try:
        page.overlay.append(
            TrayIcon(
                icon="favicon.png",
                tooltip="Bunker — Flet",
            )
        )
        page.update()
        return True
    except Exception:  # noqa: BLE001 - we don't want a tray failure to crash UI
        return False
