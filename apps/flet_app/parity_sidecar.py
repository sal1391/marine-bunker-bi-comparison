"""Parity sidecar — a tiny Flask server on :8088 that exposes /parity/export.

Flet's web runtime is a Flutter app served over WebSockets; the underlying
HTTP listener is not trivially extensible with arbitrary routes. Rather than
hack into Flet's transport, we run a sibling Flask process whose only job is
to answer the cross-framework parity test with byte-identical CSV.

The harness boots ``app.py`` (which spawns this sidecar) and hits port 8088.
"""
from __future__ import annotations

from datetime import date as _date

from flask import Flask, Response, request

from bunker_shared.data import filter_data, get_data

app = Flask(__name__)


@app.route("/parity/export")
def parity_export() -> Response:
    df = get_data()
    ports_q = request.args.get("ports")
    grades_q = request.args.get("grades")
    segments_q = request.args.get("segments")
    start_q = request.args.get("start")
    end_q = request.args.get("end")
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
    return Response(filtered.to_csv(index=False), mimetype="text/csv")


@app.route("/")
def root() -> Response:
    """Health probe used by the parity harness to detect readiness."""
    return Response("ok", mimetype="text/plain")


if __name__ == "__main__":
    # Disable the reloader so the test harness can cleanly terminate the
    # process (no orphaned werkzeug child).
    app.run(host="127.0.0.1", port=8088, debug=False, use_reloader=False)
