"""Smoke-test every app by booting it the same way `./scripts/run.ps1` does,
hitting its user-facing URL, and reporting OK / FAIL.

Usage:
    python -m uv run python scripts/smoke_all.py

Each app gets up to 60 seconds to bind its port (Reflex/Flet can be slow to
warm up on first boot but warm cache should be fast).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil


REPO_ROOT = Path(__file__).resolve().parent.parent


APPS = [
    # (label, app_dir_relative, user_facing_port, path_to_hit)
    ("Dash",    "apps/dash_app",    8006, "/"),
    ("Django",  "apps/django_app",  8001, "/"),
    ("Flask",   "apps/flask_app",   8002, "/"),
    ("FastAPI", "apps/fastapi_app", 8003, "/"),
    ("NiceGUI", "apps/nicegui_app", 8004, "/"),
    ("Reflex",  "apps/reflex_app",  8005, "/"),
    ("Panel",   "apps/panel_app",   8007, "/"),
    ("Flet",    "apps/flet_app",    8008, "/"),
]


def _resolve_app_python(app_dir: Path) -> list[str]:
    """Pick the app's own .venv python if present; fall back to `python -m uv run`."""
    if sys.platform == "win32":
        candidates = [app_dir / ".venv" / "Scripts" / "python.exe"]
    else:
        candidates = [app_dir / ".venv" / "bin" / "python"]
    for c in candidates:
        if c.exists():
            return [str(c), "app.py"]
    return [sys.executable, "-m", "uv", "run", "python", "app.py"]


def _child_env() -> dict[str, str]:
    """Inherit the parent env but strip VIRTUAL_ENV so the child uses its own venv."""
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    env["BUNKER_PARITY_MODE"] = "1"  # disable autoreload across apps
    return env


def _kill_tree(pid: int) -> None:
    try:
        parent = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return
    children = parent.children(recursive=True)
    for child in children:
        try:
            child.terminate()
        except psutil.NoSuchProcess:
            pass
    parent.terminate()
    gone, alive = psutil.wait_procs(children + [parent], timeout=8)
    for proc in alive:
        try:
            proc.kill()
        except psutil.NoSuchProcess:
            pass


def smoke(label: str, app_dir_rel: str, port: int, path: str, timeout_seconds: int = 60) -> str:
    app_dir = REPO_ROOT / app_dir_rel
    if not app_dir.exists():
        return f"SKIP — {app_dir_rel} does not exist"

    cmd = _resolve_app_python(app_dir)
    log_path = REPO_ROOT / f".smoke-{label.lower()}.log"

    with open(log_path, "wb") as log:
        proc = subprocess.Popen(
            cmd, cwd=app_dir, env=_child_env(),
            stdout=log, stderr=subprocess.STDOUT,
        )

    try:
        deadline = time.time() + timeout_seconds
        last_err = None
        while time.time() < deadline:
            try:
                r = httpx.get(f"http://127.0.0.1:{port}{path}", timeout=2.0)
                if r.status_code < 500:
                    elapsed = timeout_seconds - (deadline - time.time())
                    return f"OK   HTTP {r.status_code}  port {port}  ({elapsed:.1f}s)"
            except Exception as e:
                last_err = e
            time.sleep(1.0)
        return f"FAIL — never bound port {port} within {timeout_seconds}s (last error: {last_err})"
    finally:
        _kill_tree(proc.pid)
        # give OS a moment to release the port
        time.sleep(2)


def main() -> int:
    print("Smoke-testing every app at its user-facing URL")
    print("=" * 60)
    results = []
    for label, app_dir, port, path in APPS:
        # Reflex needs more time on cold cache; bump its timeout
        timeout = 180 if label == "Reflex" else 60
        print(f"\n[{label}] booting from {app_dir} on port {port}...")
        result = smoke(label, app_dir, port, path, timeout_seconds=timeout)
        results.append((label, port, result))
        print(f"[{label}] {result}")

    print()
    print("=" * 60)
    print("Summary:")
    ok = 0
    for label, port, result in results:
        marker = "[OK]  " if result.startswith("OK") else "[FAIL]"
        print(f"  {marker}  {label:<8}  http://localhost:{port}/  ->  {result}")
        if result.startswith("OK"):
            ok += 1
    print(f"\n{ok}/{len(APPS)} apps responded with a non-5xx HTTP status.")
    return 0 if ok == len(APPS) else 1


if __name__ == "__main__":
    sys.exit(main())
