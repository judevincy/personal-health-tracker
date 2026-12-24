"""Shared state for one config entry: who is tracked, their latest readings, refresh."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .const import CONF_EXCLUDED, CONF_PEOPLE, DOMAIN
from .selection import MAX_AGE, Reading, best_readings
from .snapshot import phones

REFRESH = timedelta(minutes=1)


def signal(entry_id: str) -> str:
    return f"{DOMAIN}_update_{entry_id}"


class Hub:
    def __init__(self, hass: HomeAssistant, entry) -> None:
        self.hass = hass
        self.entry = entry
        self.people: list[dict] = entry.data[CONF_PEOPLE]
        self.readings: dict[str, dict[str, Reading]] = {p["name"]: {} for p in self.people}
        self.last_refresh = None

    @callback
    def refresh(self, _now=None) -> None:
        reports = {r.device_id: r for r in phones(self.hass)}
        now = dt_util.utcnow()
        states = {
            s.entity_id: (s.state, s.attributes.get("unit_of_measurement"), s.last_reported)
            for s in self.hass.states.async_all("sensor")
        }
        for person in self.people:
            order = [reports[d] for d in person["devices"] if d in reports]
            self.readings[person["name"]] = best_readings(order, states, now=now, excluded=set(self.entry.data.get(CONF_EXCLUDED, [])))
            self._update_issue(person["name"], bool(self.readings[person["name"]]))
        self.last_refresh = now
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))

    def _update_issue(self, name: str, has_fresh: bool) -> None:
        issue_id = f"no_fresh_data_{self.entry.entry_id}_{name}"
        if has_fresh:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        else:
            ir.async_create_issue(
                self.hass, DOMAIN, issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="no_fresh_data",
                translation_placeholders={"person": name, "hours": str(int(MAX_AGE.total_seconds() // 3600))},
            )

    def clear_issues(self) -> None:
        for person in self.people:
            ir.async_delete_issue(self.hass, DOMAIN, f"no_fresh_data_{self.entry.entry_id}_{person['name']}")
