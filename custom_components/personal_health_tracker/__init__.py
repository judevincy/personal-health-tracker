"""Personal Health Tracker in Home Assistant."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

from .const import DOMAIN

PLATFORMS = ["sensor"]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Serve the illustrations so the setup pages can show them."""
    from pathlib import Path

    from homeassistant.components.http import StaticPathConfig

    img = Path(__file__).parent / "www" / "img"
    await hass.http.async_register_static_paths(
        [StaticPathConfig("/personal_health_tracker/img", str(img), True)]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})
    from pathlib import Path

    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    card = Path(__file__).parent / "www" / "personal-health-card.js"
    if not hass.data[DOMAIN].get("card"):
        await hass.http.async_register_static_paths(
            [StaticPathConfig("/personal_health_tracker/card.js", str(card), False)]
        )
        add_extra_js_url(hass, "/personal_health_tracker/card.js")
        hass.data[DOMAIN]["card"] = True
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
