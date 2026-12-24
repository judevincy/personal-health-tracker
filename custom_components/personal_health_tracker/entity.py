"""Shared base for this integration's entities: one device per person."""
from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.util import slugify

from .const import DOMAIN, VERSION
from .hub import Hub, signal


def person_device(entry_id: str, person: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_{slugify(person)}")},
        name=person,
        manufacturer="Personal Health Tracker",
        model="Health summary",
        sw_version=VERSION,
        configuration_url="homeassistant://config/integrations/integration/personal_health_tracker",
    )


class PersonEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: Hub, person: str) -> None:
        self.hub = hub
        self.person = person
        self._attr_device_info = person_device(hub.entry.entry_id, person)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal(self.hub.entry.entry_id), self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
