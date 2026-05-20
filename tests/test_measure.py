from __future__ import annotations

from pathlib import Path

import pytest

import scripts.measure as measure


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_count_loc_excludes_comments_and_blank_lines(tmp_path):
    f = tmp_path / "demo.py"
    f.write_text(
        "# a comment\n"
        "\n"
        "def foo():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    assert measure.count_loc(tmp_path) == 2


def test_count_direct_deps_from_pyproject(tmp_path):
    pp = tmp_path / "pyproject.toml"
    pp.write_text(
        '[project]\nname="x"\ndependencies = ["dash>=2.17", "plotly>=5.20", '
        '"pandas>=2.2", "bunker-shared"]\n',
        encoding="utf-8",
    )
    assert measure.count_direct_deps(tmp_path) == 4


def test_collect_known_apps_returns_only_present_apps():
    rows = measure.collect(REPO_ROOT)
    names = {r["framework"] for r in rows}
    assert "Dash" in names
    # Other frameworks scaffolded later will appear automatically
