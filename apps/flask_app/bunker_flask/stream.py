"""Server-Sent Events Blueprint — showcase #3.

Streams a rotating list of fake market headlines to the dashboard's marquee.
The base template subscribes via ``EventSource('/stream/headlines')``.
"""
from __future__ import annotations

import itertools
import time
from typing import Iterator

from flask import Blueprint, Response

stream_bp = Blueprint("stream", __name__)


HEADLINES: list[str] = [
    "SGP VLSFO +$24.10 — Asian demand strengthens on tightening supply",
    "RTM HSFO -$8.40 — European cracks slip as inventories build",
    "FJR MGO +$31.20 — Middle East gasoil bid amid bunker arbitrage",
    "HOU HSFO -$4.75 — Gulf Coast spread narrows on refinery turnarounds",
    "PAN VLSFO +$11.80 — Canal traffic supports residual demand",
    "GIB MGO +$18.30 — West Med MGO rallies on strong cruise calls",
    "ALG VLSFO -$3.20 — Algeciras lifts slow on lower transhipment flows",
    "HKG HSFO +$6.90 — South China barge premiums firm",
    "SGP/RTM east-west spread widens to $32 — arb window reopens",
    "VLSFO crack vs Brent at 6-week high — refiners chasing residual margin",
]


def _headline_stream() -> Iterator[str]:
    """Yield SSE-formatted messages forever, rotating through HEADLINES."""
    for headline in itertools.cycle(HEADLINES):
        # SSE wire format: ``data: <payload>\n\n``
        yield f"data: {headline}\n\n"
        time.sleep(4.0)


@stream_bp.route("/stream/headlines")
def headlines():
    """Stream headlines as ``text/event-stream``.

    Note: this is a long-lived response. Flask's dev server needs threaded
    mode (set by ``app.py``) so other requests don't block while the stream
    is open.
    """
    return Response(
        _headline_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable proxy buffering if behind nginx
        },
    )
