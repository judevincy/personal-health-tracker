import pathlib
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from custom_components.personal_health_tracker.freshness import real_times  # noqa: E402

START = datetime(2026, 1, 10, 12, 0, tzinfo=timezone.utc)
OLD = START - timedelta(days=3)


def test_restored_value_keeps_its_old_time():
    states = {"sensor.a": ("70", "bpm", START - timedelta(seconds=5))}
    out, memory = real_times(states, {"sensor.a": ["70", OLD.isoformat()]}, START)
    assert out["sensor.a"][2] == OLD
    assert memory["sensor.a"][1] == OLD.isoformat()


def test_new_message_from_phone_wins():
    later = START + timedelta(minutes=5)
    for value in ("70", "71"):
        out, _ = real_times({"sensor.a": (value, "bpm", later)}, {"sensor.a": ["70", OLD.isoformat()]}, START)
        assert out["sensor.a"][2] == later


def test_unavailable_does_not_forget():
    out, memory = real_times({"sensor.a": ("unavailable", None, START)}, {"sensor.a": ["70", OLD.isoformat()]}, START)
    assert memory["sensor.a"] == ["70", OLD.isoformat()]
