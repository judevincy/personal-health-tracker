"""'Refresh now' button per person."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .entity import PersonEntity
from .hub import Hub


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    hub: Hub = entry.runtime_data
    add([RefreshNow(hub, p["name"]) for p in hub.people])


class RefreshNow(PersonEntity, ButtonEntity):
    _attr_icon = "mdi:refresh"
    _attr_name = "Refresh now"

    def __init__(self, hub: Hub, person: str) -> None:
        super().__init__(hub, person)
        self._attr_unique_id = f"{hub.entry.entry_id}_{slugify(person)}_refresh"

    async def async_press(self) -> None:
        self.hub.refresh()
