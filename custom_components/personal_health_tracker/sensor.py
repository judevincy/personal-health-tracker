"""One summary sensor per person and metric, filled from that person's first phone with fresh data."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .const import CONF_MIRROR, DOMAIN
from .entity import PersonEntity
from .hub import Hub, signal
from .metrics import BY_KEY


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    add([Summary(hub, p["name"]) for p in hub.people] + [LastData(hub, p["name"]) for p in hub.people])
    if not entry.data.get(CONF_MIRROR, False):
        _remove_copies(hass, entry)
        return

    known: set[tuple[str, str]] = set()

    @callback
    def add_new() -> None:
        new = []
        for person, readings in hub.readings.items():
            for key in readings:
                if (person, key) not in known:
                    known.add((person, key))
                    new.append(HealthSensor(hub, person, key))
        if new:
            add(new)

    entry.async_on_unload(async_dispatcher_connect(hass, signal(entry.entry_id), add_new))
    add_new()


def _remove_copies(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Copies are optional and off by default: drop any copy sensor made by an earlier version."""
    registry = er.async_get(hass)
    keep = ("_last_data", "_summary")
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        if ent.domain == "sensor" and not ent.unique_id.endswith(keep):
            registry.async_remove(ent.entity_id)


class HealthSensor(PersonEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, hub: Hub, person: str, key: str) -> None:
        super().__init__(hub, person)
        self.key = key
        metric = BY_KEY[key]
        self._attr_unique_id = f"{hub.entry.entry_id}_{slugify(person)}_{key}"
        self._attr_name = metric.label
        self._attr_native_unit_of_measurement = metric.unit or None

    @property
    def _reading(self):
        return self.hub.readings.get(self.person, {}).get(self.key)

    @property
    def available(self) -> bool:
        return self._reading is not None

    @property
    def native_value(self):
        r = self._reading
        return r.value if r else None

    @property
    def extra_state_attributes(self):
        r = self._reading
        if r is None:
            return {}
        return {"source_entity": r.entity_id, "source_device": r.device_name,
                "source_platform": r.platform, "group": BY_KEY[self.key].group}


class LastData(PersonEntity, SensorEntity):
    """When this person's newest live reading arrived. Shows in the Activity panel with its time."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:clock-check-outline"
    _attr_name = "Last data received"

    def __init__(self, hub: Hub, person: str) -> None:
        super().__init__(hub, person)
        self._attr_unique_id = f"{hub.entry.entry_id}_{slugify(person)}_last_data"

    @property
    def native_value(self):
        times = [r.updated for r in self.hub.readings.get(self.person, {}).values() if r.updated]
        return max(times) if times else None

    @property
    def extra_state_attributes(self):
        return {"person": self.person}


class Summary(PersonEntity, SensorEntity):
    """Points at the original sensors: which one is the best live source for each metric.

    State is the number of metrics with live data. The attribute 'sources' holds, per metric,
    the original entity, its label, group, current value and unit.
    """

    _attr_icon = "mdi:heart-pulse"
    _attr_name = "Health summary"
    _attr_native_unit_of_measurement = "metrics"
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The values are already in the history of the original sensors: do not save them twice.
    _unrecorded_attributes = frozenset({"sources"})

    def __init__(self, hub: Hub, person: str) -> None:
        super().__init__(hub, person)
        self._attr_unique_id = f"{hub.entry.entry_id}_{slugify(person)}_summary"

    @property
    def native_value(self):
        return len(self.hub.readings.get(self.person, {}))

    @property
    def extra_state_attributes(self):
        out = {}
        for key, r in self.hub.readings.get(self.person, {}).items():
            m = BY_KEY[key]
            out[key] = {"label": m.label, "group": m.group, "value": r.value, "unit": r.unit,
                        "entity": r.entity_id, "device": r.device_name}
        return {"person": self.person, "sources": out}
