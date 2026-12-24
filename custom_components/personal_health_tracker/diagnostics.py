"""Diagnostics download. Health values are never included, only which metrics are live."""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .hub import Hub


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub: Hub = entry.runtime_data
    return {
        "people": [
            {
                "devices_chosen": len(p["devices"]),
                "live_metrics": sorted(hub.readings.get(p["name"], {})),
            }
            for p in hub.people
        ],
        "last_refresh": hub.last_refresh.isoformat() if hub.last_refresh else None,
        "history_days": entry.data.get("history_days"),
    }
