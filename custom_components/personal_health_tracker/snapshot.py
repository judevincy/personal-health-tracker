"""Read registries and states from Home Assistant and run discovery."""
from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .discovery import DeviceReport, discover


def phones(hass: HomeAssistant) -> list[DeviceReport]:
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    entities = [
        {
            "entity_id": e.entity_id,
            "unique_id": e.unique_id,
            "platform": e.platform,
            "device_id": e.device_id,
            "disabled_by": e.disabled_by.value if e.disabled_by else None,
        }
        for e in ent_reg.entities.values()
        if e.platform == "mobile_app"
    ]
    devices = {
        d.id: {"name": d.name_by_user or d.name, "manufacturer": d.manufacturer}
        for d in dev_reg.devices.values()
        if any(i[0] == "mobile_app" for i in d.identifiers)
    }
    states = {s.entity_id: s.state for s in hass.states.async_all("sensor")}
    return discover(entities, devices, states)
