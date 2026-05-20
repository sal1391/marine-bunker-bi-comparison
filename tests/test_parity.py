"""Parity test: each implemented app must return byte-identical CSV for a
fixed filter set against /export. Currently only the Dash app is implemented.
As more apps come online, register them in APPS_UNDER_TEST.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import httpx
import pandas as pd
import pytest

from bunker_shared.data import get_data, filter_data
from bunker_shared._constants import PORTS


APPS_UNDER_TEST = {
    "dash": {"dir": "apps/dash_app", "port": 8006, "path": "/parity/export"},
    "django": {"dir": "apps/django_app", "port": 8001, "path": "/parity/export"},
    "flask": {"dir": "apps/flask_app", "port": 8002, "path": "/parity/export"},
    "fastapi": {"dir": "apps/fastapi_app", "port": 8003, "path": "/parity/export"},
    "nicegui": {"dir": "apps/nicegui_app", "port": 8004, "path": "/parity/export"},
}


# A reference CSV computed directly from the shared layer.
def _expected_csv() -> str:
    df = get_data()
    filtered = filter_data(df, ports=PORTS[:3], grades=["VLSFO"])
    return filtered.to_csv(index=False)


def _free_port_is(port: int) -> bool:
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def _resolve_app_python(app_dir: Path) -> str:
    """Return a python executable that can import the app's deps.

    Prefer the app's own .venv (Windows: Scripts/, POSIX: bin/) so we don't
    depend on `uv` being importable from whichever interpreter is running
    pytest. Fall back to `sys.executable -m uv run` if no venv exists yet.
    """
    win = app_dir / ".venv" / "Scripts" / "python.exe"
    posix = app_dir / ".venv" / "bin" / "python"
    if win.exists():
        return str(win)
    if posix.exists():
        return str(posix)
    return ""  # signal: fall back to uv


@pytest.mark.parametrize("app_name", list(APPS_UNDER_TEST.keys()))
def test_app_export_matches_shared_layer(app_name, repo_root):
    cfg = APPS_UNDER_TEST[app_name]
    workdir = repo_root / cfg["dir"]
    port = cfg["port"]
    path = cfg["path"]

    assert _free_port_is(port), f"port {port} already in use; stop any running {app_name} instance"

    # Strip VIRTUAL_ENV from the child env so the app's interpreter doesn't
    # get steered back to the root venv we're running pytest from.
    child_env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    child_env["BUNKER_PARITY_MODE"] = "1"

    app_py = _resolve_app_python(workdir)
    if app_py:
        cmd = [app_py, "app.py"]
    else:
        # `uv` isn't on PATH, so go through `python -m uv run`
        cmd = [sys.executable, "-m", "uv", "run", "python", "app.py"]

    proc = subprocess.Popen(
        cmd,
        cwd=workdir,
        env=child_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait up to 30s for the app to bind
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/", timeout=1.0)
                if r.status_code < 500:
                    break
            except Exception:
                pass
            time.sleep(0.5)
        else:
            pytest.fail(f"{app_name} did not start within 30s")

        params = {"ports": ",".join(PORTS[:3]), "grades": "VLSFO"}
        r = httpx.get(f"http://127.0.0.1:{port}{path}", params=params, timeout=10.0)
        assert r.status_code == 200
        assert r.text.strip() == _expected_csv().strip()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_parity_csv_baseline_is_stable():
    """Sanity test that runs even when APPS_UNDER_TEST is empty."""
    csv = _expected_csv()
    assert csv.count("\n") > 10
    assert "date,port,grade" in csv
