"""Install flow: notice, consent, devices, discovery, people, history, backup check.

Every page after the first has a "Go back" tick box (Home Assistant flows have no native back
button). Ticking it and pressing Submit returns to the previous page with earlier answers kept.
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_RECONFIGURE, ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    CONF_CONSENT, CONF_EXCLUDED, CONF_HISTORY_DAYS, CONF_MIRROR, CONF_NOTICE_ACCEPTED, CONF_PEOPLE,
    DOMAIN, HISTORY_CHOICES, MEDICAL_NOTICE,
)
from .discovery import DISABLED, HAS_DATA
from .snapshot import phones

BACK = vol.Optional("back", default=False)


def _backup_password_set(hass) -> bool | None:
    """True/False when HA tells us, None when we cannot tell (then the user confirms by hand)."""
    try:
        from homeassistant.components.backup import async_get_manager

        manager = async_get_manager(hass)
        return bool(manager.config.data.create_backup.password)
    except Exception:  # noqa: BLE001 - API differs between HA versions
        return None


def _label(r) -> str:
    kind = "Apple Health" if r.platform == "ios" else "Health Connect"
    return f"{r.name} ({kind}, {r.count(HAS_DATA)} with data, {r.count(DISABLED)} off)"


class HealthTrackerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._selected: list[str] = []   # device ids the user chose to track
        self._history = "30"
        self._mirror = False

    def _chosen(self):
        return [r for r in phones(self.hass) if r.device_id in self._selected]

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        from . import async_ensure_static

        await async_ensure_static(self.hass)   # so the page illustrations load
        return await self.async_step_notice()

    # Change people, devices and history later, without removing the integration
    async def async_step_reconfigure(self, user_input=None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        self._data = {**entry.data}
        self._data.pop(CONF_PEOPLE, None)          # people are asked again
        self._mirror = bool(entry.data.get(CONF_MIRROR, False))
        self._data[CONF_EXCLUDED] = list(entry.data.get(CONF_EXCLUDED, []))
        self._selected = sorted({d for p in entry.data.get(CONF_PEOPLE, []) for d in p["devices"]})
        return await self.async_step_devices()

    # 1. medical notice
    async def async_step_notice(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input.get("accept"):
                self._data[CONF_NOTICE_ACCEPTED] = True
                return await self.async_step_consent()
            errors["base"] = "notice_required"
        return self.async_show_form(
            step_id="notice",
            data_schema=vol.Schema({vol.Optional("accept", default=bool(self._data.get(CONF_NOTICE_ACCEPTED))): bool}),
            description_placeholders={"notice": MEDICAL_NOTICE},
            errors=errors,
        )

    # 2. consent: one person may agree for all, or each person agrees
    async def async_step_consent(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        prev = self._data.get(CONF_CONSENT, {})
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_notice()
            if not user_input.get("by", "").strip():
                errors["by"] = "name_required"
            elif not user_input.get("agree"):
                errors["base"] = "consent_required"
            else:
                self._data[CONF_CONSENT] = {"by": user_input["by"].strip(), "mode": user_input["mode"]}
                return await self.async_step_devices()
        return self.async_show_form(
            step_id="consent",
            data_schema=vol.Schema({
                vol.Optional("by", default=prev.get("by", "")): str,
                vol.Optional("mode", default=prev.get("mode", "one_for_all")): vol.In(["one_for_all", "each_person"]),
                vol.Optional("agree", default=bool(prev)): bool,
                BACK: bool,
            }),
            errors=errors,
        )

    # 3. choose which devices to track (nothing is touched on the others)
    async def async_step_devices(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input.get("back") and self.source != SOURCE_RECONFIGURE:
                return await self.async_step_consent()
            if user_input.get("devices"):
                self._selected = list(user_input["devices"])
                return await self.async_step_discover()
            errors["base"] = "no_devices"
        options = [selector.SelectOptionDict(value=r.device_id, label=_label(r)) for r in phones(self.hass)]
        return self.async_show_form(
            step_id="devices",
            data_schema=vol.Schema({
                vol.Optional("devices", default=self._selected): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
                BACK: bool,
            }),
            errors=errors,
        )

    # 4 + 5. discovery and permissions, for the chosen devices only
    async def async_step_discover(self, user_input=None) -> ConfigFlowResult:
        reports = self._chosen()
        lines = [_label(r) for r in reports]
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_devices()
            if user_input.get("enable_switched_off"):
                reg = er.async_get(self.hass)
                for r in reports:
                    for s in r.sensors:
                        if s.status == DISABLED:
                            reg.async_update_entity(s.entity_id, disabled_by=None)
            if user_input.get("recheck"):
                return await self.async_step_discover()
            return await self.async_step_sensors()
        return self.async_show_form(
            step_id="discover",
            data_schema=vol.Schema({
                vol.Optional("enable_switched_off", default=False): bool,
                vol.Optional("recheck", default=False): bool,
                BACK: bool,
            }),
            description_placeholders={"found": "\n".join(lines) or "No devices chosen."},
        )

    # choose which sensors to use: everything, by group, or one by one
    def _found(self):
        return {s.entity_id: (s, r) for r in self._chosen() for s in r.sensors if s.status != DISABLED}

    async def async_step_sensors(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_discover()
            mode = user_input.get("how", "all")
            if mode == "all":
                self._data[CONF_EXCLUDED] = []
                return await self.async_step_people()
            return await self.async_step_sensors_groups() if mode == "groups" else await self.async_step_sensors_pick()
        return self.async_show_form(
            step_id="sensors",
            data_schema=vol.Schema({
                vol.Optional("how", default="all"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=["all", "groups", "one_by_one"], translation_key="sensor_mode",
                        mode=selector.SelectSelectorMode.LIST,
                    )
                ),
                BACK: bool,
            }),
            description_placeholders={"count": str(len(self._found()))},
        )

    async def async_step_sensors_groups(self, user_input=None) -> ConfigFlowResult:
        found = self._found()
        groups = {}
        for eid, (s, _r) in found.items():
            groups.setdefault(s.metric.group, []).append(eid)
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_sensors()
            use = set(user_input.get("groups", []))
            self._data[CONF_EXCLUDED] = sorted(e for g, ids in groups.items() if g not in use for e in ids)
            return await self.async_step_people()
        options = [selector.SelectOptionDict(value=g, label=f"{g.title()} ({len(ids)})") for g, ids in sorted(groups.items())]
        return self.async_show_form(
            step_id="sensors_groups",
            data_schema=vol.Schema({
                vol.Optional("groups", default=sorted(groups)): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
                BACK: bool,
            }),
        )

    async def async_step_sensors_pick(self, user_input=None) -> ConfigFlowResult:
        found = self._found()
        previous = set(self._data.get(CONF_EXCLUDED, []))
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_sensors()
            use = set(user_input.get("use", []))
            self._data[CONF_EXCLUDED] = sorted(e for e in found if e not in use)
            return await self.async_step_people()
        options = [
            selector.SelectOptionDict(
                value=eid,
                label=f"{s.metric.group.title()} / {s.metric.label} - {r.name}" + ("" if s.status == HAS_DATA else " (no data yet)"),
            )
            for eid, (s, r) in sorted(found.items(), key=lambda kv: (kv[1][0].metric.group, kv[1][0].metric.label, kv[1][1].name))
        ]
        return self.async_show_form(
            step_id="sensors_pick",
            data_schema=vol.Schema({
                vol.Optional("use", default=[e for e in found if e not in previous]): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
                BACK: bool,
            }),
        )

    # people and device order (several people allowed)
    async def async_step_people(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input.get("back"):
                self._data.pop(CONF_PEOPLE, None)
                return await self.async_step_sensors()
            if not user_input.get("name", "").strip():
                errors["name"] = "name_required"
            elif not user_input.get("devices"):
                errors["devices"] = "no_devices"
            else:
                self._data.setdefault(CONF_PEOPLE, []).append(
                    {"name": user_input["name"].strip(), "devices": user_input["devices"]}
                )
                if user_input.get("add_another"):
                    return await self.async_step_people()
                return await self.async_step_history()
        options = [selector.SelectOptionDict(value=r.device_id, label=_label(r)) for r in self._chosen()]
        return self.async_show_form(
            step_id="people",
            data_schema=vol.Schema({
                vol.Optional("name", default=""): str,
                vol.Optional("devices", default=[]): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True)
                ),
                vol.Optional("add_another", default=False): bool,
                BACK: bool,
            }),
            errors=errors,
        )

    # 6. history
    async def async_step_history(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            if user_input.get("back"):
                self._data.pop(CONF_PEOPLE, None)
                return await self.async_step_people()
            self._history = user_input["history"]
            self._data[CONF_HISTORY_DAYS] = HISTORY_CHOICES[self._history]
            self._mirror = bool(user_input.get("mirror", False))
            self._data[CONF_MIRROR] = self._mirror
            return await self.async_step_backup()
        return self.async_show_form(
            step_id="history",
            data_schema=vol.Schema({
                vol.Optional("history", default=self._history): vol.In(list(HISTORY_CHOICES)),
                vol.Optional("mirror", default=self._mirror): bool,
                BACK: bool,
            }),
        )

    # 7. encrypted backup check
    async def async_step_backup(self, user_input=None) -> ConfigFlowResult:
        status = _backup_password_set(self.hass)
        errors = {}
        if user_input is not None:
            if user_input.get("back"):
                return await self.async_step_history()
            if status is False and not user_input.get("understood"):
                errors["base"] = "backup_not_encrypted"
            elif self.source == SOURCE_RECONFIGURE:
                return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data=self._data)
            else:
                return self.async_create_entry(title="Personal Health Tracker", data=self._data)
        schema = {BACK: bool}
        if status is not True:
            schema = {vol.Optional("understood", default=False): bool, BACK: bool}
        return self.async_show_form(
            step_id="backup",
            data_schema=vol.Schema(schema),
            description_placeholders={"status": self._status_text(status)},
            errors=errors,
        )

    @staticmethod
    def _status_text(status) -> str:
        return {
            True: "Backups are encrypted.",
            False: "Backups are NOT encrypted. Health data will be inside them. Turn on a backup password in Settings > System > Backups.",
            None: "Could not check backup encryption. Confirm you have turned it on.",
        }[status]
