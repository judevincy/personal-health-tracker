"""Personal Health Tracker in Home Assistant."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

from .const import DOMAIN

PLATFORMS = ["sensor", "binary_sensor", "button"]


async def async_ensure_static(hass: HomeAssistant) -> None:
    """Serve the illustrations and the card file. Safe to call many times.

    The setup pages need the illustrations before any config entry exists, so the config flow
    calls this too.
    """
    from pathlib import Path

    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    store = hass.data.setdefault(DOMAIN, {})
    if store.get("static"):
        return
    base = Path(__file__).parent / "www"
    await hass.http.async_register_static_paths([
        StaticPathConfig("/personal_health_tracker/img", str(base / "img"), True),
        StaticPathConfig("/personal_health_tracker/card.js", str(base / "personal-health-card.js"), False),
    ])
    add_extra_js_url(hass, "/personal_health_tracker/card.js")
    store["static"] = True


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    await async_ensure_static(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from homeassistant.helpers.event import async_track_time_interval

    from .hub import REFRESH, Hub

    await async_ensure_static(hass)
    entry.runtime_data = hub = Hub(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    hub.refresh()
    entry.async_on_unload(async_track_time_interval(hass, hub.refresh, REFRESH))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        entry.runtime_data.clear_issues()
    return ok
