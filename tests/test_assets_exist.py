from pathlib import Path

import bunker_shared


ASSETS_DIR = Path(bunker_shared.__file__).parent / "assets"


def test_bunker_css_exists_and_is_nonempty():
    css = ASSETS_DIR / "bunker.css"
    assert css.exists()
    assert css.stat().st_size > 500


def test_bunker_css_contains_palette_tokens():
    css_text = (ASSETS_DIR / "bunker.css").read_text(encoding="utf-8")
    # Sanity: the CSS uses the locked palette
    assert "#fa5300" in css_text
    assert "#0a8754" in css_text
    assert "#c5283d" in css_text
    assert "Georgia" in css_text
    assert "Inter" in css_text
