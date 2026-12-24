"""Install flow (the people step asks which phones are active): notice, consent, sensor discovery, permissions, history, backup check, people."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    CONF_CONSENT, CONF_HISTORY_DAYS, CONF_NOTICE_ACCEPTED, CONF_PEOPLE,
    DOMAIN, HISTORY_CHOICES, MEDICAL_NOTICE,
)
from .discovery import DISABLED, HAS_DATA
from .snapshot import phones


def _backup_password_set(hass) -> bool | None:
    """True/False when HA tells us, None when we cannot tell (then the user confirms by hand)."""
    try:
        from homeassistant.components.backup import async_get_manager

        manager = async_get_manager(hass)
        return bool(manager.config.data.create_backup.password)
    except Exception:  # noqa: BLE001 - API differs between HA versions
        return None


class HealthTrackerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._selected: list[str] = []   # device ids the user chose to track

    def _chosen(self):
        return [r for r in phones(self.hass) if r.device_id in self._selected]

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return await self.async_step_notice()

    # 1. medical notice
    async def async_step_notice(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            self._data[CONF_NOTICE_ACCEPTED] = True
            return await self.async_step_consent()
        return self.async_show_form(
            step_id="notice",
            data_schema=vol.Schema({vol.Required("accept"): bool}),
            description_placeholders={"notice": MEDICAL_NOTICE},
        )

    # 2. consent: one person may agree for all, or each person agrees
    async def async_step_consent(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            if not user_input["agree"]:
                return self.async_abort(reason="consent_required")
            self._data[CONF_CONSENT] = {"by": user_input["by"], "mode": user_input["mode"]}
            return await self.async_step_devices()
        return self.async_show_form(
            step_id="consent",
            data_schema=vol.Schema({
                vol.Required("by"): str,
                vol.Required("mode", default="one_for_all"): vol.In(["one_for_all", "each_person"]),
                vol.Required("agree"): bool,
            }),
        )

    # 3. choose which devices to track (nothing is touched on the others)
    async def async_step_devices(self, user_input=None) -> ConfigFlowResult:
        reports = phones(self.hass)
        errors = {}
        if user_input is not None:
            if user_input["devices"]:
                self._selected = list(user_input["devices"])
                return await self.async_step_discover()
            errors["base"] = "no_devices"
        options = [
            selector.SelectOptionDict(
                value=r.device_id,
                label=f"{r.name} ({'Apple Health' if r.platform == 'ios' else 'Health Connect'}, "
                      f"{r.count(HAS_DATA)} with data, {r.count(DISABLED)} off)",
            )
            for r in reports
        ]
        return self.async_show_form(
            step_id="devices",
            data_schema=vol.Schema({
                vol.Required("devices", default=self._selected): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
            }),
            errors=errors,
        )

    # 4 + 5. discovery and permissions, for the chosen devices only
    async def async_step_discover(self, user_input=None) -> ConfigFlowResult:
        reports = self._chosen()
        lines = []
        for r in reports:
            lines.append(
                f"{r.name} ({'Apple Health' if r.platform == 'ios' else 'Health Connect'}): "
                f"{r.count(HAS_DATA)} with data, {r.count(DISABLED)} switched off"
            )
        if user_input is not None:
            if user_input.get("enable_switched_off"):
                reg = er.async_get(self.hass)
                for r in reports:
                    for s in r.sensors:
                        if s.status == DISABLED:
                            reg.async_update_entity(s.entity_id, disabled_by=None)
            if user_input.get("recheck"):
                return await self.async_step_discover()
            return await self.async_step_people()
        return self.async_show_form(
            step_id="discover",
            data_schema=vol.Schema({
                vol.Optional("enable_switched_off", default=True): bool,
                vol.Optional("recheck", default=False): bool,
            }),
            description_placeholders={"found": "\n".join(lines) or "No phones found."},
        )

    # people and device order
    async def async_step_people(self, user_input=None) -> ConfigFlowResult:
        reports = self._chosen()
        options = [selector.SelectOptionDict(value=r.device_id, label=f"{r.name} ({r.count(HAS_DATA)} sensors with data)") for r in reports]
        if user_input is not None:
            # only phones the user says are active are kept
            self._data.setdefault(CONF_PEOPLE, []).append(
                {"name": user_input["name"], "devices": user_input["devices"]}
            )
            if user_input.get("add_another"):
                return await self.async_step_people()
            return await self.async_step_history()
        return self.async_show_form(
            step_id="people",
            data_schema=vol.Schema({
                vol.Required("name"): str,
                vol.Required("devices"): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
                vol.Optional("add_another", default=False): bool,
            }),
        )

    # 5. history
    async def async_step_history(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            self._data[CONF_HISTORY_DAYS] = HISTORY_CHOICES[user_input["history"]]
            return await self.async_step_backup()
        return self.async_show_form(
            step_id="history",
            data_schema=vol.Schema({
                vol.Required("history", default="30"): vol.In(list(HISTORY_CHOICES)),
            }),
        )

    # 6. encrypted backup check
    async def async_step_backup(self, user_input=None) -> ConfigFlowResult:
        status = _backup_password_set(self.hass)
        if user_input is not None:
            if status is False and not user_input.get("understood"):
                return self.async_show_form(step_id="backup", errors={"base": "backup_not_encrypted"},
                                            data_schema=self._backup_schema(status),
                                            description_placeholders={"status": self._status_text(status)})
            return self.async_create_entry(title="Personal Health Tracker", data=self._data)
        return self.async_show_form(
            step_id="backup",
            data_schema=self._backup_schema(status),
            description_placeholders={"status": self._status_text(status)},
        )

    @staticmethod
    def _backup_schema(status):
        if status is True:
            return vol.Schema({})
        return vol.Schema({vol.Required("understood", default=False): bool})

    @staticmethod
    def _status_text(status) -> str:
        return {
            True: "Backups are encrypted.",
            False: "Backups are NOT encrypted. Health data will be inside them. Turn on a backup password in Settings > System > Backups.",
            None: "Could not check backup encryption. Confirm you have turned it on.",
        }[status]
