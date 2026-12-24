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
    import hashlib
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
    # The query string changes whenever the card file changes, so browsers and proxies
    # (Cloudflare caches .js for hours) fetch the new card instead of an old copy.
    card = base / "personal-health-card.js"
    version = await hass.async_add_executor_job(lambda: hashlib.md5(card.read_bytes()).hexdigest()[:8])
    add_extra_js_url(hass, f"/personal_health_tracker/card.js?v={version}")
    store["static"] = True


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    await async_ensure_static(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from homeassistant.helpers.event import async_track_time_interval

    from .hub import REFRESH, Hub

    await async_ensure_static(hass)
    entry.runtime_data = hub = Hub(hass, entry)
    await hub.async_load()
    _remove_old_people(hass, entry, hub.people)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    hub.refresh()
    entry.async_on_unload(async_track_time_interval(hass, hub.refresh, REFRESH))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


def _remove_old_people(hass: HomeAssistant, entry: ConfigEntry, people: list[dict]) -> None:
    """Remove the device (and so the entities) of anyone no longer in the setup."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.util import slugify

    wanted = {(DOMAIN, f"{entry.entry_id}_{slugify(p['name'])}") for p in people}
    registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if not device.identifiers & wanted:
            registry.async_remove_device(device.id)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Deleting the integration also deletes the values it remembered."""
    from homeassistant.helpers.storage import Store

    from .hub import store_key

    await Store(hass, 1, store_key(entry.entry_id)).async_remove()


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_save()
        entry.runtime_data.clear_issues()
    return ok
