import plotly.graph_objects as go
import plotly.io as pio

from bunker_shared.style import (
    PLOTLY_TEMPLATE, PLOTLY_TEMPLATE_NAME, register_template, COLORS,
)


def test_template_is_dict_with_layout():
    assert isinstance(PLOTLY_TEMPLATE, dict)
    assert "layout" in PLOTLY_TEMPLATE


def test_template_paper_bg_is_white():
    assert PLOTLY_TEMPLATE["layout"]["paper_bgcolor"] == COLORS["bg"]


def test_register_template_registers_under_name():
    register_template()
    assert PLOTLY_TEMPLATE_NAME in pio.templates


def test_figure_with_template_picks_up_palette():
    register_template()
    fig = go.Figure(layout={"template": PLOTLY_TEMPLATE_NAME})
    assert fig.layout.template.layout.paper_bgcolor == COLORS["bg"]
