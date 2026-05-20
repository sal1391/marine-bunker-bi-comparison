"""Collect comparison metrics for every implemented app and emit a markdown table.

Usage:
  uv run python scripts/measure.py            # print table to stdout
  uv run python scripts/measure.py --write    # update README.md between markers
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

try:
    import tomllib  # py311+
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore


REPO_ROOT = Path(__file__).resolve().parent.parent

APP_NAMES = {
    "django_app": "Django",
    "flask_app": "Flask",
    "fastapi_app": "FastAPI",
    "nicegui_app": "NiceGUI",
    "reflex_app": "Reflex",
    "dash_app": "Dash",
    "panel_app": "Panel",
    "flet_app": "Flet",
}


def count_loc(directory: Path) -> int:
    """Count non-blank, non-comment-only Python lines under `directory`."""
    total = 0
    for f in directory.rglob("*.py"):
        if any(part in {".venv", "__pycache__", "build", "dist"} for part in f.parts):
            continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                continue
            total += 1
    return total


def count_direct_deps(app_dir: Path) -> int:
    pp = app_dir / "pyproject.toml"
    if not pp.exists():
        return 0
    data = tomllib.loads(pp.read_text(encoding="utf-8"))
    return len(data.get("project", {}).get("dependencies", []))


def cold_start_seconds(app_dir: Path) -> float | str:
    """Best-effort cold-start measurement. Returns float (seconds) or '—'.

    Not implemented for every app yet; returns '—' if there is no `app.py`.
    """
    if not (app_dir / "app.py").exists():
        return "—"
    # A real measurement would boot the app as a subprocess and poll;
    # we keep this a stub for now and rely on README per-app prose.
    return "—"


def collect(repo_root: Path = REPO_ROOT) -> list[dict]:
    rows = []
    apps_dir = repo_root / "apps"
    if not apps_dir.exists():
        return rows
    for d in sorted(apps_dir.iterdir()):
        if not d.is_dir() or d.name not in APP_NAMES:
            continue
        # An app counts as "present" only if it has a pyproject.toml
        if not (d / "pyproject.toml").exists():
            continue
        rows.append({
            "framework": APP_NAMES[d.name],
            "loc": count_loc(d),
            "deps": count_direct_deps(d),
            "cold_start": cold_start_seconds(d),
            "dir": d.name,
        })
    return rows


def render_markdown(rows: list[dict]) -> str:
    if not rows:
        return "_(no apps implemented yet)_"
    header = "| Framework | LOC | Direct deps | Cold start | App dir |"
    sep = "|-----------|-----|-------------|------------|---------|"
    lines = [header, sep]
    for r in rows:
        lines.append(
            f"| {r['framework']} | {r['loc']} | {r['deps']} | "
            f"{r['cold_start']} | `apps/{r['dir']}/` |"
        )
    return "\n".join(lines)


MARK_BEGIN = "<!-- BEGIN measure.py -->"
MARK_END = "<!-- END measure.py -->"


def update_readme(readme: Path, table_md: str) -> None:
    text = readme.read_text(encoding="utf-8")
    new_block = f"{MARK_BEGIN}\n{table_md}\n{MARK_END}"
    pattern = re.compile(re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END), re.S)
    if not pattern.search(text):
        # No markers yet — append a section
        text = text.rstrip() + "\n\n## Comparison\n\n" + new_block + "\n"
    else:
        text = pattern.sub(new_block, text)
    readme.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Update README.md in place")
    args = ap.parse_args()

    rows = collect(REPO_ROOT)
    table = render_markdown(rows)
    if args.write:
        update_readme(REPO_ROOT / "README.md", table)
        print(f"Updated README.md ({len(rows)} apps).")
    else:
        print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
