"""Keep a reading's real age across Home Assistant restarts.

Pure Python. After a restart Home Assistant restores each phone sensor's last value and stamps
it with the restart time, which would make old data look new. We remember (value, time) for each
sensor, and when an unchanged value carries a stamp from before we started, we use the
remembered time. A new message from the phone always has a later stamp and wins.
"""
from __future__ import annotations

from datetime import datetime


def real_times(states: dict, remembered: dict, started: datetime) -> tuple[dict, dict]:
    """``states``: entity_id -> (state, unit, last_reported).
    ``remembered``: entity_id -> [state, iso time]. Returns (corrected states, new memory)."""
    out, memory = {}, dict(remembered)
    for entity_id, (state, unit, reported) in states.items():
        seen = remembered.get(entity_id)
        if state in ("unavailable", "unknown", ""):
            out[entity_id] = (state, unit, reported)      # keep the memory for when it returns
            continue
        when = reported
        if seen and seen[0] == state and reported is not None and reported <= started:
            when = datetime.fromisoformat(seen[1])
        out[entity_id] = (state, unit, when)
        if when is not None:
            memory[entity_id] = [state, when.isoformat()]
    return out, memory
