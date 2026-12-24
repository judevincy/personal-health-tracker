"""'Fresh data' per person: on while at least one reading is newer than 48 hours."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .entity import PersonEntity
from .hub import Hub


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    add([FreshData(hub, p["name"]) for p in hub.people])


class FreshData(PersonEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:heart-pulse"
    _attr_name = "Fresh data"

    def __init__(self, hub: Hub, person: str) -> None:
        super().__init__(hub, person)
        self._attr_unique_id = f"{hub.entry.entry_id}_{slugify(person)}_fresh_data"

    @property
    def is_on(self) -> bool:
        return bool(self.hub.readings.get(self.person))

    @property
    def extra_state_attributes(self):
        r = self.hub.readings.get(self.person, {})
        return {"live_metrics": len(r), "sources": sorted({x.device_name for x in r.values()})}
