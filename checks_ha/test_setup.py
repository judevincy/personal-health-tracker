"""Setup, reconfigure and removal, with two made-up phones."""
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.personal_health_tracker.const import DOMAIN


def _phone(hass, name, maker, sensors):
    entry = MockConfigEntry(domain="mobile_app", title=name, data={})
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", name)}, name=name, manufacturer=maker
    )
    for suffix, value, unit in sensors:
        ent = er.async_get(hass).async_get_or_create(
            "sensor", "mobile_app", f"{name}_{suffix}", device_id=device.id, suggested_object_id=f"{name}_{suffix}"
        )
        hass.states.async_set(ent.entity_id, value, {"unit_of_measurement": unit})
    return device.id


@pytest.fixture
async def phones(recorder_mock, hass, enable_custom_integrations):
    assert await async_setup_component(hass, "http", {})
    hass.config.components.update({"mobile_app", "frontend", "backup"})
    alex = _phone(hass, "alex_iphone", "Apple", [("health_heart_rate", "72", "bpm"), ("health_steps", "100", "steps")])
    sam = _phone(hass, "sam_android", "samsung", [("health_connect_steps", "50", "steps")])
    with patch("custom_components.personal_health_tracker.async_ensure_static"):
        yield alex, sam


async def _to_people(hass, devices, result):
    step = hass.config_entries.flow.async_configure
    if result["step_id"] == "notice":
        result = await step(result["flow_id"], {"accept": True})
        result = await step(result["flow_id"], {"by": "Alex", "agree": True})
    result = await step(result["flow_id"], {"devices": devices})
    result = await step(result["flow_id"], {})
    return await step(result["flow_id"], {"how": "all"})


async def _finish(hass, result):
    step = hass.config_entries.flow.async_configure
    result = await step(result["flow_id"], {"mirror": False})
    asks = "understood" in str(result["data_schema"].schema)
    result = await step(result["flow_id"], {"understood": True} if asks else {})
    await hass.async_block_till_done()
    return result


async def _setup(hass, people):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await _to_people(hass, sorted({d for _, ds in people for d in ds}), result)
    for i, (name, devices) in enumerate(people):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": name, "devices": devices, "add_another": i < len(people) - 1}
        )
    result = await _finish(hass, result)
    assert result["type"] == "create_entry"
    return hass.config_entries.async_entries(DOMAIN)[0]


async def test_setup_and_values(phones, hass):
    alex, sam = phones
    entry = await _setup(hass, [("Alex", [alex]), ("Sam", [sam])])
    state = hass.states.get("sensor.alex_health_summary")
    assert state.state == "2"
    assert state.attributes["person"] == "Alex"
    assert "sources" in state.state_info["unrecorded_attributes"]
    assert hass.states.get("sensor.alex_last_data_received").attributes["person"] == "Alex"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_same_name_is_refused(phones, hass):
    alex, sam = phones
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await _to_people(hass, [alex, sam], result)
    step = hass.config_entries.flow.async_configure
    result = await step(result["flow_id"], {"name": "Alex", "devices": [alex], "add_another": True})
    result = await step(result["flow_id"], {"name": "alex ", "devices": [sam]})
    assert result["errors"] == {"name": "duplicate_name"}


async def test_removed_person_is_removed(phones, hass):
    alex, sam = phones
    entry = await _setup(hass, [("Alex", [alex]), ("Sam", [sam])])
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    result = await _to_people(hass, [alex], result)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Alex", "devices": [alex]})
    assert (await _finish(hass, result))["reason"] == "reconfigure_successful"
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert entities and not [e for e in entities if "sam" in e.entity_id]
    assert [d.name for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)] == ["Alex"]
    assert hass.states.get("sensor.sam_health_summary") is None


async def test_delete_removes_remembered_values(phones, hass, hass_storage):
    alex, _ = phones
    entry = await _setup(hass, [("Alex", [alex])])
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert [k for k in hass_storage if k.startswith(DOMAIN)]
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not [k for k in hass_storage if k.startswith(DOMAIN)]
