"""The config file follows names and enabled states changed in Home Assistant."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.epsnet.config_edit import Change, apply_changes, target_of, update_text
from custom_components.epsnet.config_file import dump_config, load_config
from custom_components.epsnet.const import DOMAIN
from custom_components.epsnet.file_catalog import first_config
from custom_components.epsnet.pubfile import parse_pub_text
from tests.test_config_file import COMMANDS, _house, _set_up, as_version_1
from tests.test_integration import (
    PROGRAM_VARIABLES,
    _config_text,
    _patch_plc_with_a_program_layout,
)



@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def _no_plc_on_the_network():
    with patch("custom_components.epsnet.config_flow.async_search_plcs", AsyncMock(return_value=[])):
        yield


@pytest.fixture(autouse=True)
def _no_program_checksum_read():
    with patch(
        "custom_components.epsnet.program_watch.read_program_checksum",
        AsyncMock(return_value=None),
    ):
        yield


RELAY_2 = "switch.sa2_012m_2b3c_relay_2"
UP_1 = "binary_sensor.wsb2_40_1a2b_button_1_up"
UP_1_PRESS = "button.wsb2_40_1a2b_button_1_up_press"


def test_a_change_touches_its_key_and_nothing_else():
    config = first_config(_house().program_layout, parse_pub_text(PROGRAM_VARIABLES), "en")
    text = dump_config(config).replace(
        "      re2:\n        name: Relay 2\n",
        "      re2:\n        # the pump in the cellar\n        name: Relay 2\n",
    )
    assert target_of(config, "sa2-012m-1_re2") == ("sa2-012m-1", "re2")
    assert target_of(config, "var:PartyMode") == (None, "PartyMode")
    # the entity that writes a press has no keys of its own in the file
    assert target_of(config, "wsb2-40-1_up1_press") is None
    assert target_of(config, "var:NoSuch") is None

    changes = [
        Change("sa2-012m-1", "re2", "name", "Pump"),
        Change("sa2-012m-1", "re2", "enabled", False),
        Change("sa2-012m-1", None, "name", "Cellar"),
        Change(None, "PartyMode", "enabled", True),
        Change(None, "PartyMode", "name", "Party"),
        # what the file does not have is left out
        Change("sa2-012m-1", "re99", "name", "Nothing"),
    ]
    wanted = apply_changes(config, changes)
    after = update_text(text, wanted)
    assert load_config(after) == wanted
    assert (
        "    name: Cellar\n" in after
        and "      re2:\n        # the pump in the cellar\n        name: Pump\n"
        "        enabled: false\n" in after
    )
    party = after[after.index("    - var: PartyMode\n"):]
    assert "      name: Party\n      enabled: true\n" in party[: party.index("    - var:", 5)]
    # enabled again: the key says so, it is not taken out
    again = update_text(after, apply_changes(wanted, [Change("sa2-012m-1", "re2", "enabled", True)]))
    assert "        name: Pump\n        enabled: true\n" in again


def test_a_variable_the_user_listed_keeps_its_place_and_comments():
    config = first_config(_house().program_layout, (), "en")
    text = dump_config(config).replace(
        "  custom: []\n",
        "  custom:\n"
        "    # counted by the flow meter\n"
        "    - var: Litres\n"
        "      address: R 500\n"
        "      type: UINT\n",
    )
    config = load_config(text)
    wanted = apply_changes(config, [Change(None, "Litres", "name", "Water used")])
    after = update_text(text, wanted)
    assert (
        "    # counted by the flow meter\n    - var: Litres\n      name: Water used\n" in after
    )
    assert load_config(after) == wanted


async def _nothing_to_apply(hass: HomeAssistant, entry) -> bool:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "apply_file"}
    )
    return (result["type"], result["step_id"]) == (FlowResultType.FORM, "apply_file_nothing")


async def test_enabling_and_disabling_in_home_assistant_is_written_into_the_file(
    hass: HomeAssistant,
) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        registry.async_update_entity(RELAY_2, disabled_by=er.RegistryEntryDisabler.USER)
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "      re2:\n        name: Relay 2\n        enabled: false\n" in text
        # the file and what is applied are still the same
        assert await _nothing_to_apply(hass, entry)
        assert registry.async_get(RELAY_2).disabled_by is er.RegistryEntryDisabler.USER

        registry.async_update_entity(RELAY_2, disabled_by=None)
        await hass.async_block_till_done()
        assert "        name: Relay 2\n        enabled: true\n" in await _config_text(hass, entry)

        # the entity that writes a press: what is set on it stays in Home Assistant
        before = await _config_text(hass, entry)
        registry.async_update_entity(UP_1_PRESS, disabled_by=er.RegistryEntryDisabler.USER)
        await hass.async_block_till_done()
        assert await _config_text(hass, entry) == before
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_name_typed_in_home_assistant_becomes_the_name_in_the_file(
    hass: HomeAssistant,
) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        registry.async_update_entity(RELAY_2, name="Pump")
        registry.async_update_entity(UP_1, name="Hall")
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "      re2:\n        name: Pump\n" in text
        assert "      up1:\n        name: Hall\n" in text
        # one name, the integration's: Home Assistant's override is cleared
        relay = registry.async_get(RELAY_2)
        assert (relay.name, relay.original_name) == (None, "Pump")
        assert hass.states.get(RELAY_2).name == "SA2-012M 2B3C Pump"
        # what is named after the button follows
        assert registry.async_get(UP_1_PRESS).original_name == "Hall press"
        assert await _nothing_to_apply(hass, entry)

        # it holds over a restart of the integration
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get(RELAY_2).name == "SA2-012M 2B3C Pump"
        assert registry.async_get(RELAY_2).name is None

        # a name typed for the entity that writes a press stays in Home Assistant
        registry.async_update_entity(UP_1_PRESS, name="Ring")
        await hass.async_block_till_done()
        assert registry.async_get(UP_1_PRESS).name == "Ring"
        assert "Ring" not in await _config_text(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_name_typed_for_a_device_becomes_the_modules_name(hass: HomeAssistant) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        devices = dr.async_get(hass)
        device_id = er.async_get(hass).async_get(RELAY_2).device_id
        devices.async_update_device(device_id, name_by_user="Garage relays")
        await hass.async_block_till_done()
        assert "    cib_address: 2B3C\n    name: Garage relays\n" in await _config_text(hass, entry)
        device = devices.async_get(device_id)
        assert (device.name, device.name_by_user) == ("Garage relays", None)
        assert hass.states.get(RELAY_2).name == "Garage relays Relay 2"
        # the entity ID is the one Home Assistant made first
        assert await _nothing_to_apply(hass, entry)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert devices.async_get(device_id).name == "Garage relays"
        assert hass.states.get(RELAY_2).name == "Garage relays Relay 2"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_edits_waiting_in_the_file_stay_and_stay_unapplied(hass: HomeAssistant) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = await _config_text(hass, entry)
        edited = text.replace(
            "      re3:\n        name: Relay 3\n",
            "      re3:\n        # mine\n        name: Fan\n",
        ).replace("      re2:\n        name: Relay 2\n", "      re2:\n        name: Typed in the file\n")
        await hass.async_add_executor_job(path.write_text, edited, "utf-8")

        registry.async_update_entity(RELAY_2, name="Pump")
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        # the later change wins for its key; the other edit and the comment stay
        assert "      re2:\n        name: Pump\n" in text
        assert "      re3:\n        # mine\n        name: Fan\n" in text
        # and the other edit is not applied by this
        assert registry.async_get("switch.sa2_012m_2b3c_relay_3").original_name == "Relay 3"
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        assert result["step_id"] == "apply_confirm"
        assert result["description_placeholders"]["changed"] == "1"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_file_that_cannot_be_read_gets_the_change_once_it_reads_again(
    hass: HomeAssistant,
) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        good = await _config_text(hass, entry)
        broken = good.replace("modules:\n", "modules: [\n", 1)
        await hass.async_add_executor_job(path.write_text, broken, "utf-8")

        registry.async_update_entity(RELAY_2, name="Pump")
        await hass.async_block_till_done()
        # Home Assistant shows the name; the half-edited file is left alone
        assert hass.states.get(RELAY_2).name == "SA2-012M 2B3C Pump"
        assert await _config_text(hass, entry) == broken

        # corrected, with an edit of the user's own: the next apply brings the name
        await hass.async_add_executor_job(
            path.write_text,
            good.replace("      re3:\n        name: Relay 3\n", "      re3:\n        name: Fan\n"),
            "utf-8",
        )
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        assert result["step_id"] == "apply_confirm"
        assert result["description_placeholders"]["changed"] == "1"
        text = await _config_text(hass, entry)
        assert "      re2:\n        name: Pump\n" in text and "        name: Fan\n" in text
        await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": False}
        )
        await hass.async_block_till_done()
        assert hass.states.get(RELAY_2).name == "SA2-012M 2B3C Pump"
        assert registry.async_get("switch.sa2_012m_2b3c_relay_3").original_name == "Fan"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_changes_made_while_the_integration_was_not_running_are_caught_up(
    hass: HomeAssistant,
) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        devices = dr.async_get(hass)
        device_id = registry.async_get(RELAY_2).device_id
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

        registry.async_update_entity(RELAY_2, name="Pump")
        registry.async_update_entity(
            "switch.sa2_012m_2b3c_relay_3", disabled_by=er.RegistryEntryDisabler.USER
        )
        devices.async_update_device(device_id, name_by_user="Garage relays")
        await hass.async_block_till_done()
        assert "name: Pump" not in await hass.async_add_executor_job(
            Path(hass.config.path("epsnet", "cpu_127_0_0_1.yaml")).read_text, "utf-8"
        )

        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "    name: Garage relays\n" in text
        assert "      re2:\n        name: Pump\n" in text
        assert "      re3:\n        name: Relay 3\n        enabled: false\n" in text
        assert registry.async_get(RELAY_2).name is None
        assert hass.states.get(RELAY_2).name == "Garage relays Pump"
        device = devices.async_get(device_id)
        assert (device.name, device.name_by_user) == ("Garage relays", None)
        assert await _nothing_to_apply(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_file_still_decides_when_it_is_applied(hass: HomeAssistant) -> None:
    """The last change wins: after one in Home Assistant, one in the file."""
    from tests.test_integration import _change_config

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        registry.async_update_entity(RELAY_2, disabled_by=er.RegistryEntryDisabler.USER)
        registry.async_update_entity(RELAY_2, name="Pump")
        await hass.async_block_till_done()
        await _change_config(
            hass, entry,
            "        name: Pump\n        enabled: false\n",
            "        name: Cellar pump\n        enabled: true\n",
        )
        relay = registry.async_get(RELAY_2)
        assert (relay.disabled_by, relay.original_name) == (None, "Cellar pump")
        assert "        name: Cellar pump\n        enabled: true\n" in await _config_text(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_diagnostics_carry_the_config_without_the_users_own_words(
    hass: HomeAssistant, tmp_path
) -> None:
    from custom_components.epsnet.const import CONF_ANONYMIZE_DIAGNOSTICS
    from custom_components.epsnet.diagnostics import async_get_config_entry_diagnostics
    from tests.test_integration import FREE_NAMES, _set_up_with_file

    with _patch_plc_with_a_program_layout():
        entry = await _set_up_with_file(hass, tmp_path, FREE_NAMES)
        er.async_get(hass).async_update_entity(RELAY_2, name="Cellar pump")
        await hass.async_block_till_done()

        part = (await async_get_config_entry_diagnostics(hass, entry))["config_file"]
        assert (part["file"], part["file_is_what_is_applied"], part["file_problems"]) == (
            "cpu_127_0_0_1.yaml", True, 0)
        assert part["changes_waiting_for_the_file"] == 0
        text = "\n".join(part["applied"])
        # neither the names shown in Home Assistant nor the program's own words
        assert "Cellar" not in text and "Balcony" not in text
        hidden = load_config(text)
        relays = next(m for m in hidden.modules if m.id == "sa2-012m-1")
        assert relays.channels["re2"].name.startswith("name ")
        # what a report is read for is all there
        applied = load_config(await _config_text(hass, entry))
        assert [(m.id, m.type, m.cib_address, list(m.channels)) for m in hidden.modules] == [
            (m.id, m.type, m.cib_address, list(m.channels)) for m in applied.modules
        ]
        assert [(v.address_text, v.data_type, v.channel) for v in hidden.variables] == [
            (v.address_text, v.data_type, v.channel) for v in applied.variables
        ]
        assert hidden.rules[0].properties == applied.rules[0].properties

        # names shown on the user's word; a file that cannot be read is reported
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_ANONYMIZE_DIAGNOSTICS: False}
        )
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        good = await _config_text(hass, entry)
        await hass.async_add_executor_job(
            path.write_text, good.replace("version: 3\n", "version: 7\n"), "utf-8"
        )
        part = (await async_get_config_entry_diagnostics(hass, entry))["config_file"]
        assert part["applied"] == good.split("\n")
        assert not part["file_is_what_is_applied"]
        assert len(part["file_problems"]) == 1 and "version" in part["file_problems"][0]
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_version_1_file_becomes_version_2_at_the_start(hass: HomeAssistant) -> None:
    from custom_components.epsnet.config_store import _store

    # a PLC that stores its variable names: the file has every renamed word
    with _patch_plc_with_a_program_layout(COMMANDS):
        entry = await _set_up(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        applied_text = await _config_text(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)

        store = _store(hass, entry)
        applied = await store.async_load()
        old_applied = as_version_1(applied_text)
        for word in ("\nversion: 1\n", "\n  free:", "\n  attach:", "      used_by: ", "      by: pattern",
                     "    program_name: HALL\n", "        program_name: state_HALL_light_stairs\n"):
            assert word in old_applied, word
        await store.async_save({**applied, "text": old_applied})
        # the file has a comment and an edit that is not applied yet
        on_disk = old_applied.replace(
            "      re3:\n        name: Relay 3\n", "      re3:\n        # mine\n        name: Fan\n"
        )
        await hass.async_add_executor_job(path.write_text, on_disk, "utf-8")

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        text = await hass.async_add_executor_job(path.read_text, "utf-8")
        assert "\nversion: 3\n" in text and "\n  other:" in text
        for word in ("free:", "attach:", "used_by:", " by:", "program_name:"):
            assert word not in text, word
        assert "      re3:\n        # mine\n        name: Fan\n" in text
        stored = (await store.async_load())["text"]
        assert stored == applied_text
        # the edit is still waiting to be applied, nothing else differs
        assert text == applied_text.replace(
            "      re3:\n        name: Relay 3\n", "      re3:\n        # mine\n        name: Fan\n"
        )
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_version_1_file_put_back_is_applied_as_version_2(hass: HomeAssistant) -> None:
    from custom_components.epsnet.config_store import _store
    from tests.test_integration import _change_config

    with _patch_plc_with_a_program_layout(COMMANDS):
        entry = await _set_up(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        applied_text = await _config_text(hass, entry)
        # a file from before the update, put in place while the integration runs
        await hass.async_add_executor_job(path.write_text, as_version_1(applied_text), "utf-8")
        await _change_config(hass, entry, "        name: Relay 3\n", "        name: Fan\n")
        text = await _config_text(hass, entry)
        assert text == applied_text.replace("        name: Relay 3\n", "        name: Fan\n")
        assert (await _store(hass, entry).async_load())["text"] == text
        assert hass.states.get("switch.sa2_012m_2b3c_relay_3").name == "SA2-012M 2B3C Fan"
        await hass.config_entries.async_unload(entry.entry_id)

