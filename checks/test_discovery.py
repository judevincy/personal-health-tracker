import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from custom_components.personal_health_tracker.discovery import DISABLED, HAS_DATA, NO_DATA, discover  # noqa: E402
from custom_components.personal_health_tracker.metrics import match_unique_id  # noqa: E402

FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "real_home.json").read_text())


def reports():
    return {r.name: r for r in discover(FIX["entities"], FIX["devices"], FIX["states"])}


def test_iphone_se_finds_all_33_apple_health_sensors():
    se = reports()["iPhone SE"]
    assert se.platform == "ios"
    assert len(se.sensors) == 33
    assert se.count(HAS_DATA) == 21
    assert se.count(NO_DATA) == 12
    assert se.count(DISABLED) == 0


def test_galaxy_s24_finds_health_connect_sensors_and_flags_disabled_ones():
    s24 = reports()["Galaxy S24"]
    assert s24.platform == "android"
    assert len(s24.sensors) == 36
    assert s24.count(DISABLED) == 28
    assert s24.count(HAS_DATA) == 7
    assert s24.count(NO_DATA) == 1  # blood glucose: registered, no data


def test_phone_standard_steps_sensor_is_not_a_health_connect_sensor():
    s24 = reports()["Galaxy S24"]
    ids = {s.entity_id for s in s24.sensors}
    assert "sensor.s24_steps_sensor" not in ids
    assert "sensor.s24_daily_steps" in ids


def test_ios_pedometer_steps_are_not_apple_health_sensors():
    se = reports()["iPhone SE"]
    assert not any(s.entity_id.endswith("_phone_steps") for s in se.sensors)


def test_apple_id_pattern_does_not_match_android_id_and_back():
    assert match_unique_id("abc_health_heart_rate")[0] == "ios"
    assert match_unique_id("abc_health_connect_heart_rate")[0] == "android"
    assert match_unique_id("abc_pedometer_steps") is None
    assert match_unique_id("abc_steps_sensor") is None


def test_phone_with_no_health_sensors_needs_setup():
    ents = [{"entity_id": "sensor.x_steps", "unique_id": "H_pedometer_steps", "platform": "mobile_app", "device_id": "d1", "disabled_by": None}]
    out = discover(ents, {"d1": {"name": "Old iPhone", "manufacturer": "Apple"}}, {"sensor.x_steps": "5"})
    assert out[0].needs_setup
