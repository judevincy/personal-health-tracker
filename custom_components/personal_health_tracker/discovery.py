"""Find health sensors on every phone, from registry data alone.

Pure Python, no Home Assistant imports, so it is tested offline. The integration passes in
entity-registry rows and states.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .metrics import ANDROID, IOS, Metric, match_unique_id

UNAVAILABLE_STATES = {"unavailable", "unknown", "", None}

HAS_DATA = "has_data"          # enabled, and the state is a real value
NO_DATA = "no_data"            # enabled, but unavailable or unknown
DISABLED = "disabled"          # registered but disabled by the integration (user can enable)


@dataclass
class FoundSensor:
    entity_id: str
    metric: Metric
    status: str


@dataclass
class DeviceReport:
    device_id: str
    name: str
    platform: str                      # "ios" or "android"
    sensors: list[FoundSensor] = field(default_factory=list)

    def count(self, status: str) -> int:
        return sum(1 for s in self.sensors if s.status == status)

    @property
    def needs_setup(self) -> bool:
        """True when the phone reports no health sensor with data."""
        return self.count(HAS_DATA) == 0


def _platform_of(unique_id_platform: str) -> str:
    return unique_id_platform


def discover(
    entities: Iterable[Mapping[str, Any]],
    devices: Mapping[str, Mapping[str, Any]],
    states: Mapping[str, str],
) -> list[DeviceReport]:
    """Return one report per phone that has at least one mobile_app device.

    ``entities``: entity registry rows with entity_id, unique_id, platform, device_id, disabled_by.
    ``devices``: device registry rows keyed by id, with name and manufacturer.
    ``states``: entity_id -> state string.
    """
    reports: dict[str, DeviceReport] = {}
    # First pass: every mobile_app device becomes a report, even with no health sensors,
    # so a phone that has none is reported as needing setup.
    for ent in entities:
        if ent.get("platform") != "mobile_app" or not ent.get("device_id"):
            continue
        dev = devices.get(ent["device_id"], {})
        manufacturer = (dev.get("manufacturer") or "").lower()
        platform = IOS if manufacturer == "apple" else ANDROID
        name = dev.get("name_by_user") or dev.get("name") or ent["device_id"]
        reports.setdefault(ent["device_id"], DeviceReport(ent["device_id"], name, platform))

    for ent in entities:
        if ent.get("platform") != "mobile_app" or not ent.get("device_id"):
            continue
        match = match_unique_id(ent.get("unique_id", ""))
        if match is None:
            continue
        platform, metric = match
        report = reports[ent["device_id"]]
        if platform != report.platform:
            continue  # an Apple id on an Android device (or the reverse) is not ours
        if ent.get("disabled_by"):
            status = DISABLED
        elif states.get(ent["entity_id"]) in UNAVAILABLE_STATES:
            status = NO_DATA
        else:
            status = HAS_DATA
        report.sensors.append(FoundSensor(ent["entity_id"], metric, status))

    return sorted(reports.values(), key=lambda r: r.name.lower())
