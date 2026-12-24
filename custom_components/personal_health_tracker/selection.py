"""Pick one reading per metric from a person's phones, in the person's device order.

Rules (decided with the user):
* Each metric comes from the first device in the person's order that has a live value.
* Values from different devices are never added together. Steps in particular.
* A sensor with no data is skipped, never shown as zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from .discovery import HAS_DATA, DeviceReport
from .units import convert


@dataclass(frozen=True)
class Reading:
    metric_key: str
    value: float | str
    unit: str
    entity_id: str
    device_name: str
    platform: str


def _number(state: str) -> float | None:
    try:
        return float(state)
    except (TypeError, ValueError):
        return None


def best_readings(
    devices_in_order: Sequence[DeviceReport],
    states: Mapping[str, tuple[str, str | None]],
) -> dict[str, Reading]:
    """``states`` maps entity_id to (state, unit_of_measurement)."""
    chosen: dict[str, Reading] = {}
    for report in devices_in_order:
        for sensor in report.sensors:
            key = sensor.metric.key
            if key in chosen or sensor.status != HAS_DATA:
                continue
            raw, unit = states[sensor.entity_id]
            number = _number(raw)
            if number is None:
                value, out_unit = raw, unit or sensor.metric.unit
            else:
                value, out_unit = convert(number, unit, sensor.metric.unit)
            chosen[key] = Reading(key, value, out_unit, sensor.entity_id, report.name, report.platform)
    return chosen
