"""One summary sensor per person and metric, filled from that person's first phone with fresh data."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .entity import PersonEntity
from .hub import Hub, signal
from .metrics import BY_KEY


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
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
    add([LastData(hub, p["name"]) for p in hub.people])
    add_new()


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
