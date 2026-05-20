"""Tornado handler exposing /parity/export for the cross-app parity tests."""
from __future__ import annotations

from datetime import date as _date

import tornado.web

from bunker_shared.data import filter_data, get_data


class ParityHandler(tornado.web.RequestHandler):
    """Return a deterministic CSV slice of the shared dataset.

    Query params (all optional):
      - ports:    comma-separated subset of bunker_shared._constants.PORTS
      - grades:   comma-separated subset of GRADES
      - segments: comma-separated subset of SEGMENTS
      - start, end: ISO date strings (inclusive)
    """

    def get(self) -> None:  # noqa: D401 - Tornado handler signature
        df = get_data()

        ports_q = self.get_argument("ports", None)
        grades_q = self.get_argument("grades", None)
        segments_q = self.get_argument("segments", None)
        start_q = self.get_argument("start", None)
        end_q = self.get_argument("end", None)

        dr = None
        if start_q and end_q:
            dr = (_date.fromisoformat(start_q), _date.fromisoformat(end_q))

        filtered = filter_data(
            df,
            date_range=dr,
            ports=ports_q.split(",") if ports_q else None,
            grades=grades_q.split(",") if grades_q else None,
            segments=segments_q.split(",") if segments_q else None,
        )
        self.set_header("Content-Type", "text/csv")
        self.write(filtered.to_csv(index=False))
