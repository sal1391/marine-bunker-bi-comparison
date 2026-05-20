from bunker_shared.style import COLORS, FONTS, PORT_PALETTE
from bunker_shared._constants import PORTS


def test_colors_have_expected_keys():
    assert set(COLORS.keys()) >= {
        "bg", "bg_alt", "ink", "muted", "rule",
        "accent", "up", "down", "header_bg",
    }


def test_accent_is_bloomberg_orange():
    assert COLORS["accent"].lower() == "#fa5300"


def test_up_and_down_are_distinct():
    assert COLORS["up"] != COLORS["down"]


def test_fonts_define_serif_sans_and_tnum():
    assert "serif" in FONTS
    assert "sans" in FONTS
    assert "tnum" in FONTS


def test_port_palette_covers_every_port():
    assert set(PORT_PALETTE.keys()) == set(PORTS)


def test_port_palette_values_are_hex():
    for color in PORT_PALETTE.values():
        assert color.startswith("#")
        assert len(color) == 7
