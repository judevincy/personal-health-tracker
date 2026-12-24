import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from custom_components.personal_health_tracker.discovery import discover  # noqa: E402
from custom_components.personal_health_tracker.selection import best_readings  # noqa: E402
from custom_components.personal_health_tracker.units import convert  # noqa: E402


def _phones(rows):
    ents, devs, states = [], {}, {}
    for did, (name, maker, sensors) in rows.items():
        devs[did] = {"name": name, "manufacturer": maker}
        for n, (uid, state, unit) in enumerate(sensors):
            eid = f"sensor.{did}_{n}"
            ents.append({"entity_id": eid, "unique_id": "H_" + uid, "platform": "mobile_app", "device_id": did, "disabled_by": None})
            states[eid] = (state, unit)
    return discover(ents, devs, {k: v[0] for k, v in states.items()}), states


def test_first_device_in_order_wins_and_order_can_be_swapped():
    reports, states = _phones({
        "se": ("SE", "Apple", [("health_heart_rate", "70", "bpm")]),
        "s24": ("S24", "samsung", [("health_connect_heart_rate", "67", "bpm")]),
    })
    by = {r.name: r for r in reports}
    assert best_readings([by["SE"], by["S24"]], states)["heart_rate"].value == 70
    assert best_readings([by["S24"], by["SE"]], states)["heart_rate"].value == 67


def test_steps_are_never_added_across_devices():
    reports, states = _phones({
        "se": ("SE", "Apple", [("health_steps", "229", "steps")]),
        "s24": ("S24", "samsung", [("health_connect_steps", "10019", "steps")]),
    })
    by = {r.name: r for r in reports}
    assert best_readings([by["SE"], by["S24"]], states)["steps"].value == 229


def test_device_without_data_is_skipped_for_the_next_one():
    reports, states = _phones({
        "se": ("SE", "Apple", [("health_blood_oxygen_none", "x", None), ("health_oxygen_saturation", "unavailable", "%")]),
        "s24": ("S24", "samsung", [("health_connect_oxygen_saturation", "97", "%")]),
    })
    by = {r.name: r for r in reports}
    r = best_readings([by["SE"], by["S24"]], states)["blood_oxygen"]
    assert r.value == 97 and r.device_name == "S24"


def test_android_weight_in_grams_becomes_kilograms():
    reports, states = _phones({"s24": ("S24", "samsung", [("health_connect_weight", "78400", "g")])})
    assert best_readings(reports, states)["weight"].value == 78.4


def test_unknown_unit_is_left_alone_not_guessed():
    assert convert(5.0, "stone", "kg") == (5.0, "stone")


def test_data_older_than_48_hours_is_skipped_and_next_phone_used():
    from datetime import datetime, timedelta, timezone
    now = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
    reports, states = _phones({
        "se": ("SE", "Apple", [("health_heart_rate", "70", "bpm")]),
        "s24": ("S24", "samsung", [("health_connect_heart_rate", "67", "bpm")]),
    })
    states = {k: (*v, now - timedelta(hours=49) if k.startswith("sensor.se_") else now) for k, v in states.items()}
    by = {r.name: r for r in reports}
    assert best_readings([by["SE"], by["S24"]], states, now=now)["heart_rate"].value == 67
    fresh = {k: (*v[:2], now - timedelta(hours=47)) for k, v in states.items()}
    assert best_readings([by["SE"], by["S24"]], fresh, now=now)["heart_rate"].value == 70
    only_old = {k: (*v[:2], now - timedelta(hours=49)) for k, v in states.items()}
    assert "heart_rate" not in best_readings([by["SE"], by["S24"]], only_old, now=now)


def test_excluded_sensor_is_ignored_and_next_device_used():
    reports, states = _phones({
        "se": ("SE", "Apple", [("health_heart_rate", "70", "bpm")]),
        "s24": ("S24", "samsung", [("health_connect_heart_rate", "67", "bpm")]),
    })
    by = {r.name: r for r in reports}
    se_entity = by["SE"].sensors[0].entity_id
    got = best_readings([by["SE"], by["S24"]], states, excluded={se_entity})
    assert got["heart_rate"].value == 67
