import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from custom_components.personal_health_tracker.alerts import Rule, check
from custom_components.personal_health_tracker.widgets import android_template, ios_sensor_list


def test_template_hides_unavailable():
    t = android_template(["sensor.alex_steps"], ["Steps"])
    assert "not in ['unavailable','unknown']" in t and "sensor.alex_steps" in t


def test_ios_limits():
    with pytest.raises(ValueError):
        ios_sensor_list(["a", "b"])
    assert len(ios_sensor_list(["a", "b", "c"])) == 3


def test_alert_rule():
    r = Rule("blood_oxygen", low=92)
    assert check(r, 99) is None and check(r, 90)
