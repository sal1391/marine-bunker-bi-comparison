"""Per-session filter state holder used by all widgets via NiceGUI bindings."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from bunker_shared._constants import PORTS, GRADES, SEGMENTS, START_DATE, END_DATE


@dataclass
class FilterState:
    """Reactive filter state — every widget reads/writes this object.

    The fields are plain Python types; NiceGUI's binding system polls them
    on its 100 ms tick so any mutation is automatically reflected in bound
    widgets. We additionally maintain ``version`` as a monotonic counter
    that the page-level refresh routine watches.
    """

    start_date: str = START_DATE.isoformat()
    end_date: str = END_DATE.isoformat()
    ports: list[str] = field(default_factory=lambda: list(PORTS))
    grades: list[str] = field(default_factory=lambda: list(GRADES))
    segments: list[str] = field(default_factory=lambda: list(SEGMENTS))

    # Cross-filter applied by clicking a heatmap cell. ``None`` = no drill-in.
    drill_port: str | None = None
    drill_grade: str | None = None

    # Live clock + bump counter for "something changed" listeners
    clock: str = ""
    version: int = 0

    def bump(self) -> None:
        self.version += 1

    def tick_clock(self) -> None:
        self.clock = f"LIVE · {datetime.now().strftime('%d %b %Y · %H:%M:%S')}"

    def clear_drill(self) -> None:
        if self.drill_port is not None or self.drill_grade is not None:
            self.drill_port = None
            self.drill_grade = None
            self.bump()
