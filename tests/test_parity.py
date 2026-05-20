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
    # Reflex's --env prod requires unified frontend+backend on a single port,
    # so the parity endpoint is on the same 8005 port as the user-facing UI.
    # Cold boot is slow (Next.js static export) so we give it more headroom.
    "reflex": {
        "dir": "apps/reflex_app", "port": 8005, "path": "/parity/export",
        "boot_timeout": 120,
    },
    "panel": {"dir": "apps/panel_app", "port": 8007, "path": "/parity/export"},
    # Flet's WebSocket transport isn't trivially extensible with arbitrary HTTP
    # routes, so the parity test hits a sidecar Flask process on 8088 that
    # `app.py` spawns alongside the main Flet server on 8008.
    "flet": {"dir": "apps/flet_app", "port": 8088, "path": "/parity/export"},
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
    boot_timeout = cfg.get("boot_timeout", 30)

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

    # Capture stdout/stderr to a tmp log so we can surface boot failures
    # (instead of silently timing out into DEVNULL). The file is opened in
    # binary mode because some apps emit non-UTF-8 progress bars.
    log_path = workdir / f".parity-stdout-{app_name}.log"
    log_fh = log_path.open("wb")
    proc = subprocess.Popen(
        cmd,
        cwd=workdir,
        env=child_env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
    )
    try:
        # Wait up to `boot_timeout` seconds for the app to bind. Most apps
        # come up in under 5s; Reflex statically exports a Next.js bundle
        # on first prod boot and can take ~2 minutes on a cold cache.
        deadline = time.time() + boot_timeout
        while time.time() < deadline:
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/", timeout=1.0)
                if r.status_code < 500:
                    break
            except Exception:
                pass
            time.sleep(0.5)
        else:
            # Drain the captured log and include in the failure message so
            # we don't have to dig through log files to diagnose.
            log_fh.flush()
            try:
                tail = log_path.read_bytes()[-2000:].decode("utf-8", "replace")
            except OSError:
                tail = "(could not read stdout log)"
            pytest.fail(
                f"{app_name} did not start within {boot_timeout}s.\n"
                f"--- tail of {log_path.name} ---\n{tail}"
            )

        params = {"ports": ",".join(PORTS[:3]), "grades": "VLSFO"}
        r = httpx.get(f"http://127.0.0.1:{port}{path}", params=params, timeout=10.0)
        assert r.status_code == 200
        assert r.text.strip() == _expected_csv().strip()
    finally:
        _kill_process_tree(proc)
        try:
            log_fh.close()
        except Exception:  # noqa: BLE001
            pass


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Terminate the spawned process and every descendant.

    The dash/django/etc. apps run as a single Python process so a plain
    ``proc.terminate()`` is enough. Reflex spawns granian → multiprocessing
    workers; on Windows the workers don't always die when the parent does
    (orphaned children get reparented to the System idle process and keep
    listening on the bound port). We use ``psutil`` to walk the tree and
    kill every PID explicitly.
    """
    try:
        import psutil  # type: ignore
    except ImportError:
        psutil = None  # type: ignore

    pids: list[int] = []
    if psutil is not None:
        try:
            parent = psutil.Process(proc.pid)
            pids = [p.pid for p in parent.children(recursive=True)] + [proc.pid]
        except psutil.NoSuchProcess:
            pids = [proc.pid]
    else:
        pids = [proc.pid]

    # First pass: polite SIGTERM-equivalent
    proc.terminate()
    if psutil is not None:
        for pid in pids:
            try:
                psutil.Process(pid).terminate()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass

    # Second pass: hard kill anything still alive
    if psutil is not None:
        for pid in pids:
            try:
                psutil.Process(pid).kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    try:
        proc.kill()
    except Exception:  # noqa: BLE001
        pass

    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def test_parity_csv_baseline_is_stable():
    """Sanity test that runs even when APPS_UNDER_TEST is empty."""
    csv = _expected_csv()
    assert csv.count("\n") > 10
    assert "date,port,grade" in csv
