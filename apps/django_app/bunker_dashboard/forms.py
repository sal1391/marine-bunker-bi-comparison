"""Filter rail — Django Forms.

Accepts a GET querystring matching the parity contract:
    ?start=YYYY-MM-DD&end=YYYY-MM-DD
    &ports=Singapore&ports=Rotterdam
    &grades=VLSFO&grades=HSFO
    &segments=Spot

When a list param is absent we treat that as 'no filter' (everything).
"""
from __future__ import annotations

from datetime import date

from django import forms

from bunker_shared._constants import PORTS, GRADES, SEGMENTS, START_DATE, END_DATE


class FilterForm(forms.Form):
    start = forms.DateField(
        required=False,
        initial=START_DATE,
        widget=forms.DateInput(attrs={"type": "date", "value": START_DATE.isoformat()}),
    )
    end = forms.DateField(
        required=False,
        initial=END_DATE,
        widget=forms.DateInput(attrs={"type": "date", "value": END_DATE.isoformat()}),
    )
    ports = forms.MultipleChoiceField(
        choices=[(p, p) for p in PORTS],
        required=False,
        initial=PORTS,
        widget=forms.SelectMultiple(attrs={"size": 4}),
    )
    grades = forms.MultipleChoiceField(
        choices=[(g, g) for g in GRADES],
        required=False,
        initial=GRADES,
        widget=forms.SelectMultiple(attrs={"size": 3}),
    )
    segments = forms.MultipleChoiceField(
        choices=[(s, s) for s in SEGMENTS],
        required=False,
        initial=SEGMENTS,
        widget=forms.SelectMultiple(attrs={"size": 3}),
    )


def parse_filters_from_request(request, *, parity_mode: bool = False):
    """Parse filter values from `request.GET` into kwargs for `filter_data`.

    Two modes:
      - dashboard form mode (default): repeated `?ports=A&ports=B` style.
      - parity mode: comma-joined `?ports=A,B` style (matches Dash's
        /parity/export contract).

    Returns a dict with keys: date_range, ports, grades, segments.
    'None' means 'don't filter that dimension'.
    """
    g = request.GET

    def _list(name: str) -> list[str] | None:
        if parity_mode:
            raw = g.get(name)
            if raw is None:
                return None
            return raw.split(",")
        # Form mode: getlist returns [] when absent. We want None.
        vals = g.getlist(name)
        return vals if vals else None

    start = g.get("start")
    end = g.get("end")
    dr: tuple[date, date] | None = None
    if start and end:
        try:
            dr = (date.fromisoformat(start[:10]), date.fromisoformat(end[:10]))
        except ValueError:
            dr = None

    return {
        "date_range": dr,
        "ports": _list("ports"),
        "grades": _list("grades"),
        "segments": _list("segments"),
    }
