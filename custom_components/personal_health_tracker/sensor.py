"""One summary sensor per person and metric, filled from that person's first phone with data."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util, slugify

from .const import CONF_PEOPLE, DOMAIN
from .metrics import BY_KEY
from .selection import Reading, best_readings
from .snapshot import phones

REFRESH = timedelta(minutes=1)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    people = entry.data[CONF_PEOPLE]
    known: dict[tuple[str, str], HealthSensor] = {}

    @callback_safe
    def refresh(_now=None) -> None:
        reports = {r.device_id: r for r in phones(hass)}
        states = {
            s.entity_id: (s.state, s.attributes.get("unit_of_measurement"), s.last_reported)
            for s in hass.states.async_all("sensor")
        }
        new = []
        for person in people:
            order = [reports[d] for d in person["devices"] if d in reports]
            readings = best_readings(order, states, now=dt_util.utcnow())
            for key, reading in readings.items():
                sensor = known.get((person["name"], key))
                if sensor is None:
                    sensor = HealthSensor(entry.entry_id, person["name"], key)
                    known[(person["name"], key)] = sensor
                    new.append(sensor)
                sensor.set_reading(reading)
            for (name, key), sensor in known.items():
                if name == person["name"] and key not in readings:
                    sensor.set_reading(None)
        if new:
            add(new)

    refresh()
    entry.async_on_unload(async_track_time_interval(hass, refresh, REFRESH))


def callback_safe(fn):
    from homeassistant.core import callback
    return callback(fn)


class HealthSensor(SensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry_id: str, person: str, key: str) -> None:
        metric = BY_KEY[key]
        self._reading: Reading | None = None
        self._attr_unique_id = f"{entry_id}_{slugify(person)}_{key}"
        self._attr_name = metric.label
        # one device per person, so the integration page lists people like a normal device page
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{slugify(person)}")},
            name=person,
            manufacturer="Personal Health Tracker",
            model="Health summary",
        )
        self._attr_native_unit_of_measurement = metric.unit or None

    def set_reading(self, reading: Reading | None) -> None:
        self._reading = reading
        if self.hass is not None:
            self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self._reading is not None

    @property
    def native_value(self):
        return self._reading.value if self._reading else None

    @property
    def extra_state_attributes(self):
        r = self._reading
        if r is None:
            return {}
        return {"source_entity": r.entity_id, "source_device": r.device_name, "source_platform": r.platform,
                "group": BY_KEY[r.metric_key].group}
