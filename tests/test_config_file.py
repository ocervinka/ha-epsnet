"""The config file: its format and reader, the first file, entities from it.

Synthetic programs only (the test house of test_program_entities: a wall
switch, a 12-relay module and a dimmer).
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from pathlib import Path
import re
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.epsnet.config_file import (
    MODEL_INFOS_BY_TYPE,
    ConfigFileError,
    Rule,
    channels_by_key,
    dump_config,
    load_config,
    migrate_text,
    replace_variable_lists,
)
from custom_components.epsnet.const import DOMAIN
from custom_components.epsnet.file_catalog import (
    build_file_catalog,
    first_config,
    link_used,
    with_variable_lists,
)
from custom_components.epsnet.module_names import channel_name
from custom_components.epsnet.pubfile import parse_pub_text
from tests.test_integration import (
    _CLIENT,
    FREE_NAMES,
    _change_config,
    _config_text,
    _finish_progress,
    _patch_plc_with_a_program_layout,
    _pick_found_plc,
)
from tests.test_program_entities import (
    CRC,
    DIMMER,
    HOUSE,
    RELAY,
    WSB,
    _inventory,
    _layout,
)
from tests.test_program_layout import DEVICE, MASTER, _master

EXAMPLE = """\
version: 3
settings:
  text_encoding: auto
modules:
  - id: sa2-012m-1
    type: SA2-012M
    cib_address: 2B3C
    name: Garage relays
    var_prefix: GARAGE
    channels:
      re1:
        name: Garage light
        var: garage_light
        ha_type: light
        control: commands
        commands:
          on: garage_light_ON
          off: garage_light_OFF
      re2:
        name: Relay 2
        enabled: false
  - id: wsb2-40-1
    type: WSB2-40
    cib_address: 1A2B
    name: Hall switch
    channels:
      up1:
        name: Button 1
        device_class: button
        events:
          single: scan
          double: {counter: HALL_1_DOUBLE}
  - id: da2-22m-1
    type: DA2-22M
    cib_address: 3C4D
    name: Dimmer
    channels:
      in1:
        name: Door
        device_class: door
        inverted: true
variables:
  find_commands:
    strip: ["state_"]
    patterns:
      - on: "{name}_ON"
        off: "{name}_OFF"
        toggle: "{name}_TRIG"
  custom:
    - var: HALL_1_DOUBLE
      address: R 2040
      type: UINT
  rules:
    - match: "TC{n}_TIME_*"
      ha_type: time
    - match: "*_setpoint"
      unit: "°C"
    - match: boiler_setpoint
      access: read_only
  io:
    - var: state_garage_light
      address: Y 1.0
      type: BOOL
      channel: sa2-012m-1/re1
  linked:
    - var: garage_light_ON
      address: R 100.0
      type: BOOL
      channel: sa2-012m-1/re1
      linked_by: pattern
    - var: garage_light_OFF
      address: R 100.1
      type: BOOL
      channel: sa2-012m-1/re1
      linked_by: pattern
  other:
    - var: boiler_setpoint
      address: R 120
      type: REAL
    - var: TC1_TIME_start
      address: R 130
      type: TIME
"""


def _house():
    return _inventory(_layout(HOUSE), [WSB, RELAY, DIMMER])


def _problems(text: str) -> list[tuple[int, str]]:
    with pytest.raises(ConfigFileError) as raised:
        load_config(text)
    return [(p.line, p.message) for p in raised.value.problems]


# -- the format ------------------------------------------------------------


def test_a_file_is_read_and_written_back_the_same():
    config = load_config(EXAMPLE)
    assert [m.id for m in config.modules] == ["sa2-012m-1", "wsb2-40-1", "da2-22m-1"]
    light = config.modules[0].channels["re1"]
    assert (light.name, light.ha_type, light.control) == ("Garage light", "light", "commands")
    # `on` and `off` are keys, not YAML's yes and no
    assert light.commands == {"on": "garage_light_ON", "off": "garage_light_OFF"}
    assert config.modules[0].channels["re2"].enabled is False
    button = config.modules[1].channels["up1"]
    assert button.events["single"].method == "scan"
    assert button.events["double"].counter == "HALL_1_DOUBLE"
    assert config.other[0].address_text == "R 120"
    assert load_config(dump_config(config)) == config


@pytest.mark.parametrize("address", ["4010", "0123", "1E10", "00AF"])
def test_an_address_of_digits_stays_the_text_it_is(address):
    text = EXAMPLE.replace("cib_address: 2B3C", f"cib_address: {address}")
    config = load_config(text)
    assert config.modules[0].cib_address == address
    assert load_config(dump_config(config)).modules[0].cib_address == address


def test_every_problem_is_reported_with_its_line():
    bad = (
        EXAMPLE.replace("ha_type: light", "ha_type: lamp")
        .replace("cib_address: 1A2B", "cib_address: 1A")
        .replace("on: garage_light_ON", "on: no_such_variable")
        .replace("single: scan", "double: scan")
        .replace("type: TIME", "type: TIME\n      bogus: 1")
        .replace("address: R 120", "address: R 120.1")
        .replace("    name: Dimmer\n", "")
        .replace(
            "channel: sa2-012m-1/re1\n      linked_by: pattern",
            "channel: sa2-012m-1/re99\n      linked_by: pattern",
            1,
        )
    )
    lines = bad.split("\n")
    found = _problems(bad)
    by_text = {lines[line - 1].strip(): message for line, message in found}
    assert "not possible here (possible: switch, light)" in by_text["ha_type: lamp"]
    assert "four characters printed on the module" in by_text["cib_address: 1A"]
    assert "`no_such_variable` is not in this file's variable lists" in by_text["on: no_such_variable"]
    assert "a double press cannot be scanned" in by_text["double: scan"]
    assert "`bogus` is not a key here" in by_text["bogus: 1"]
    assert "a REAL has no bit" in by_text["address: R 120.1"]
    assert by_text["- id: da2-22m-1"] == "`name` is missing"
    assert "is not a channel in this file" in by_text["- var: garage_light_ON"]
    assert len(found) == 9  # and the second `double:` of the button


def test_what_is_not_a_config_file_is_refused():
    assert _problems("modules: [")[0][0] >= 1
    assert "`version: 3` is expected" in _problems("version: 4\nmodules: []\n")[0][1]
    assert "must start with" in _problems("- a list\n")[0][1]
    unknown = EXAMPLE.replace("type: WSB2-40", "type: WSB9-99")
    assert "is not a module type this integration supports" in _problems(unknown)[0][1]
    twice = EXAMPLE.replace("id: wsb2-40-1", "id: sa2-012m-1")
    assert "is already on line" in _problems(twice)[0][1]
    wrong_key = EXAMPLE.replace("      up1:", "      re1:")
    assert "a WSB2-40 has no `re1`" in _problems(wrong_key)[0][1]
    not_an_input = EXAMPLE.replace("        enabled: false", "        inverted: true")
    assert "`inverted:` is only for an input" in _problems(not_an_input)[0][1]


def test_rules_match_whole_names_and_the_last_one_sets():
    config = load_config(EXAMPLE)
    assert Rule("TC{n}_TIME_*").matches("tc12_time_start") == {"n": "12"}
    assert Rule("TC{n}_TIME_*").matches("XTC1_TIME_start") is None
    # every other sign is itself
    assert Rule("a.b[1]~x").matches("a.b[1]~x") == {}
    assert Rule("a.b[1]~x").matches("aXb[1]~x") is None
    assert config.rule_properties("TC1_TIME_start") == {"ha_type": "time"}
    assert config.rule_properties("boiler_setpoint") == {"unit": "°C", "access": "read_only"}
    assert config.rule_properties("other") == {}


def test_every_module_type_has_keys_and_names_of_its_own():
    for info in MODEL_INFOS_BY_TYPE.values():
        channels = [c for item in info.inputs + info.outputs for c in item.channels]
        assert len(channels_by_key(info)) == len(channels), info.model
        for channel in channels:
            assert channel.file_key == channel.file_key.lower() and " " not in channel.file_key
            for language in ("en", "cs", "sk"):
                assert channel_name(channel, language)
    assert channel_name(channels_by_key(MODEL_INFOS_BY_TYPE["SA2-012M"])["re3"], "cs") == "Relé 3"
    assert channel_name(channels_by_key(MODEL_INFOS_BY_TYPE["WSB2-40"])["down2"], "en-GB") == (
        "Button 2 down")
    assert channel_name(channels_by_key(MODEL_INFOS_BY_TYPE["C-IT-0200I"])["houf"], "cs") == "hOUF"


# -- the first file --------------------------------------------------------


def test_the_first_file_lists_every_module_input_and_output():
    config = first_config(_house().program_layout, parse_pub_text(FREE_NAMES), "en")
    assert [(m.id, m.type, m.cib_address, m.name) for m in config.modules] == [
        ("wsb2-40-1", "WSB2-40", "1A2B", "WSB2-40 1A2B"),
        ("sa2-012m-1", "SA2-012M", "2B3C", "SA2-012M 2B3C"),
        ("da2-22m-1", "DA2-22M", "3C4D", "DA2-22M 3C4D"),
    ]
    assert list(config.modules[0].channels) == [
        "up1", "down1", "up2", "down2", "temperature", "green1", "red1", "green2", "red2"]
    assert config.modules[1].channels["re12"].name == "Relay 12"
    # what the map says is there too: by address at an input or output, or with the others
    assert [(v.name, v.channel) for v in config.io] == [
        ("KitchenDoorButton", "wsb2-40-1/up1"),
        ("HallTemperature", "wsb2-40-1/temperature"),
        ("BalconyLamp", "sa2-012m-1/re1"),
    ]
    assert [v.name for v in config.other] == ["HeatingSetpoint"]
    assert config.patterns[0].roles["on"] == "{name}_ON"
    assert load_config(dump_config(config)) == config


def test_names_are_written_in_the_language_of_the_setup():
    config = first_config(_house().program_layout, (), "cs")
    assert config.modules[1].channels["sw2"].name == "Tlačítko na modulu 2"
    assert config.modules[2].channels["out1"].name == "Výstup 1"
    assert config.modules[1].name == "SA2-012M 2B3C"


def test_modules_of_one_type_are_counted():
    program = _master(
        lines=(
            (MASTER, 3128, 0, 2, 0),
            (DEVICE, 3151, 0x0001, 2, 2),
            (DEVICE, 3151, 0x0002, 2, 2),
        ),
        conv_in=bytes([0x94, 0x02, 0x02]),
        conv_out=bytes([0x02, 0x02]),
    )
    config = first_config(_layout(program), (), "en")
    assert [(m.id, m.cib_address) for m in config.modules] == [
        ("sa2-012m-1", "0001"), ("sa2-012m-2", "0002")]


def test_without_the_program_layout_only_the_variables_are_known():
    config = first_config(None, parse_pub_text(FREE_NAMES), "en")
    assert config.modules == ()
    assert len(config.other) == 4


# -- entities from the file ------------------------------------------------


def _specs(catalog) -> dict:
    return {spec.key: spec for spec in catalog.entities}


def test_entities_are_what_the_file_says():
    catalog = build_file_catalog(load_config(EXAMPLE), _house())
    specs = _specs(catalog)
    assert catalog.devices_by_key["sa2-012m-1"].name == "Garage relays"
    # only the inputs and outputs the file lists
    assert {key for key in specs if key.startswith("sa2-012m-1")} == {
        "sa2-012m-1_re1", "sa2-012m-1_re2"}
    light = specs["sa2-012m-1_re1"]
    assert (light.platform, light.name) == ("light", "Garage light")
    assert (light.on_command_name, light.off_command_name) == (
        "garage_light_ON", "garage_light_OFF")
    assert not light.direct_output
    entry = catalog.entries_by_name[light.state_name]
    assert (entry.register, entry.address, entry.bit) == ("Y", 1, 0)
    relay = specs["sa2-012m-1_re2"]
    assert (relay.platform, relay.direct_output, relay.enabled_by_default) == (
        "switch", True, False)
    door = specs["da2-22m-1_in1"]
    assert (door.platform, door.device_class, door.inverted) == ("binary_sensor", "door", True)
    press = specs["wsb2-40-1_up1_press"]
    assert (press.platform, press.press_of, press.press_name) == (
        "button", "Button 1", "wsb2-40-1_up1_press")
    # variables an output or a button uses have no entity of their own
    variables = {key for key in specs if key.startswith("var:")}
    assert variables == {"var:boiler_setpoint", "var:TC1_TIME_start"}
    setpoint = specs["var:boiler_setpoint"]
    # the rules: a unit, and never written
    assert (setpoint.platform, setpoint.native_unit_of_measurement) == ("sensor", "°C")
    assert setpoint.enabled_by_default is False
    assert specs["var:TC1_TIME_start"].platform == "time"


def test_a_module_the_program_does_not_have_is_a_device_without_entities():
    text = EXAMPLE.replace("cib_address: 3C4D", "cib_address: FFFF")
    catalog = build_file_catalog(load_config(text), _house())
    assert "da2-22m-1" in catalog.devices_by_key
    assert not [key for key in _specs(catalog) if key.startswith("da2-22m-1")]
    report = {line["id"]: line for line in catalog.program_report}
    assert report["da2-22m-1"]["problems"] == ["not in the PLC program"]


def test_a_module_follows_its_address_wherever_the_program_puts_it():
    """The file ties a module to the address printed on it, not to its place
    in the program: with the modules in another order the entities stay."""
    moved = _master(
        lines=(
            (MASTER, 3128, 0, 2, 0),
            (DEVICE, 3151, 0x2B3C, 2, 2),
            (DEVICE, 3126, 0x1A2B, 3, 1),
            (DEVICE, 3101, 0x3C4D, 2, 2),
        ),
        conv_in=bytes([0x94, 0x02, 0x01, 0x93, 0x01, 0x01]),
        conv_out=bytes([0x02, 0x01, 0xC1, 0xC1]),
    )
    config = first_config(_house().program_layout, (), "en")
    before = build_file_catalog(config, _house())
    after = build_file_catalog(config, _inventory(_layout(moved), [RELAY, WSB, DIMMER]))
    assert set(_specs(before)) == set(_specs(after))
    place = lambda c: (lambda e: (e.register, e.address, e.bit))(  # noqa: E731
        c.entries_by_name["sa2-012m-1_re5"])
    assert place(before) == ("Y", 1, 4)
    assert place(after) == ("Y", 0, 4)


def test_buttons_of_the_room_controller_are_shown_but_not_pressed():
    program = _master(
        lines=((DEVICE, 3377, 0x5A5A, 11, 24),),
        conv_in=bytes([0x01, 0x95, 0x01, 0x95, 1, 1, 1, 1, 1]),
        conv_out=bytes([0x02] * 4 + [0x01] * 16),
    )
    layout = _layout(program)
    config = first_config(layout, (), "en")
    module = config.modules[0]
    assert (module.id, module.name) == ("c-rc-0011r-1", "C-RC-0011R 5A5A")
    assert module.channels["external_temperature"].enabled is False
    specs = _specs(build_file_catalog(config, _inventory(layout, [CRC])))
    assert specs["c-rc-0011r-1_button1"].platform == "binary_sensor"
    assert not [spec for spec in specs.values() if spec.platform == "button"]
    assert specs["c-rc-0011r-1_external_temperature"].enabled_by_default is False


# -- the variable lists follow the map --------------------------------------


def test_lists_are_made_again_and_the_users_part_stays_as_written():
    layout = _house().program_layout
    config = first_config(layout, parse_pub_text(FREE_NAMES), "en")
    text = dump_config(config).replace(
        "    name: SA2-012M 2B3C\n", "    name: Garage  # the box by the door\n"
    ).replace(
        "    - var: HeatingSetpoint\n      address: R 200\n      type: REAL\n",
        "    - var: HeatingSetpoint\n      address: R 200\n      type: REAL\n"
        "      name: Heating setpoint\n      enabled: true\n",
    )
    moved = FREE_NAMES.replace("HeatingSetpoint R F 200", "HeatingSetpoint R F 240").replace(
        "BalconyLamp Y B 1 .0", "BalconyLamp Y B 1 .1"
    ) + "NewCounter R W 300 UINT PUB_OUT\n"
    updated = with_variable_lists(load_config(text), layout, parse_pub_text(moved))
    new_text = replace_variable_lists(text, updated)
    assert "    name: Garage  # the box by the door\n" in new_text
    again = load_config(new_text)
    assert again == updated
    other = {v.name: v for v in again.other}
    # the new place, and what the file held about the entity
    assert (other["HeatingSetpoint"].address, other["HeatingSetpoint"].entity_name,
            other["HeatingSetpoint"].enabled) == (240, "Heating setpoint", True)
    assert other["NewCounter"].access == "read_only"
    assert {v.name: v.channel for v in again.io}["BalconyLamp"] == "sa2-012m-1/re2"

    # lists not at the end: the whole file is written anew
    rearranged = "version: 3\nvariables:\n  other: []\n  custom: []\nmodules: []\n"
    assert replace_variable_lists(rearranged, updated) == dump_config(updated)


def test_a_linked_variable_keeps_its_output_and_takes_the_new_place():
    layout = _house().program_layout
    config = load_config(EXAMPLE)
    pub = (
        "garage_light_ON R B 500 .0 BOOL PUB_INOUT\n"
        "state_garage_light Y B 1 .0 BOOL PUB_OUT\n"
    )
    updated = with_variable_lists(config, layout, parse_pub_text(pub))
    linked = {v.name: v for v in updated.linked}
    assert (linked["garage_light_ON"].address, linked["garage_light_ON"].linked_by) == (
        500, "pattern")
    # the map no longer has it: the output still names it, so it stays as it was
    assert linked["garage_light_OFF"].address == 100
    load_config(dump_config(updated))


# -- in Home Assistant ------------------------------------------------------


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


async def _set_up(hass: HomeAssistant):
    result = await _finish_progress(hass, await _pick_found_plc(hass))
    if result["type"] != FlowResultType.CREATE_ENTRY:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "inventory_only"}
        )
    await hass.async_block_till_done()
    return result["result"]


async def test_setup_writes_the_file_into_the_config_folder(hass: HomeAssistant) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        assert path == Path(hass.config.path("epsnet", "cpu_127_0_0_1.yaml"))
        text = await _config_text(hass, entry)
        assert text.startswith("# How this PLC is shown in Home Assistant.\n")
        assert "  - id: sa2-012m-1\n    type: SA2-012M\n    cib_address: 2B3C\n" in text
        # Configure shows where the file is
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["description_placeholders"]["file"] == str(path)
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_changed_file_does_nothing_until_it_is_applied(hass: HomeAssistant) -> None:
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = await _config_text(hass, entry)
        changed = text.replace("    name: SA2-012M 2B3C\n", "    name: Garage relays\n").replace(
            "      re1:\n        name: Relay 1\n", "      re1:\n        name: Garage light\n"
        )
        await hass.async_add_executor_job(path.write_text, changed, "utf-8")

        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        relay = registry.async_get("switch.sa2_012m_2b3c_relay_1")
        assert relay.original_name == "Relay 1"

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        # first what it will change: every entity of the module shows another
        # name, because the module's name is in front of each
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "apply_confirm")
        assert result["description_placeholders"] == {
            "added": "0", "changed": "24", "renamed": "24", "removed": "0", "replaced": "0",
            "enabled": "0", "disabled": "0", "unused_rules": "0",
            "new_modules": "0", "replaced_modules": "0",
        }
        assert registry.async_get("switch.sa2_012m_2b3c_relay_1").original_name == "Relay 1"
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": False}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        # the names changed; the entity IDs are the ones Home Assistant made first
        relay = registry.async_get("switch.sa2_012m_2b3c_relay_1")
        assert relay.original_name == "Garage light"
        device = dr.async_get(hass).async_get(relay.device_id)
        assert device.name == "Garage relays"
        assert hass.states.get("switch.sa2_012m_2b3c_relay_1").name == "Garage relays Garage light"

        # applying again: there is nothing to apply
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "apply_file_nothing")
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_file_with_errors_changes_nothing_and_says_where(hass: HomeAssistant) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        result = await _change_config(
            hass, entry, "      re1:\n        name: Relay 1\n",
            "      re1:\n        name: Relay 1\n        ha_type: lamp\n      re99:\n        name: x\n",
        )
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "apply_file")
        errors = result["description_placeholders"]["errors"]
        text = (await _config_text(hass, entry)).split("\n")
        line = text.index("        ha_type: lamp") + 1
        assert f"- line {line}: `ha_type: lamp` is not possible here (possible: switch, light)" in errors
        assert f"- line {line + 1}: a SA2-012M has no `re99`" in errors
        assert hass.states.get("switch.sa2_012m_2b3c_relay_1") is not None

        # corrected, "Try again" takes it
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        fixed = "\n".join(text).replace("        ha_type: lamp\n      re99:\n        name: x\n", "        ha_type: light\n")
        await hass.async_add_executor_job(path.write_text, fixed, "utf-8")
        result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["step_id"] == "apply_confirm"
        assert result["description_placeholders"]["replaced"] == "1"
        result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert hass.states.get("light.sa2_012m_2b3c_relay_1") is not None
        await hass.config_entries.async_unload(entry.entry_id)


async def test_enabled_false_is_the_start_of_the_entity(hass: HomeAssistant) -> None:
    """What a new entity starts as. One that exists keeps what Home Assistant
    holds for it."""
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        await _change_config(
            hass, entry, "      re7:\n        name: Relay 7\n",
            "      re7:\n        name: Relay 7\n        enabled: false\n",
        )
        specs = {spec.key: spec for spec in hass.data[DOMAIN][entry.entry_id].catalog.entities}
        assert specs["sa2-012m-1_re7"].enabled_by_default is False
        assert specs["sa2-012m-1_re8"].enabled_by_default is True
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_czech_home_assistant_gets_czech_names(hass: HomeAssistant) -> None:
    hass.config.language = "cs"
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        assert "        name: Tlačítko 1 nahoru\n" in await _config_text(hass, entry)
        assert hass.states.get("switch.sa2_012m_2b3c_rele_1").name == "SA2-012M 2B3C Relé 1"
        # the press of a button is named after the button, in Czech
        press = hass.states.get("button.wsb2_40_1a2b_tlacitko_1_nahoru_stisk")
        assert press.name == "WSB2-40 1A2B Tlačítko 1 nahoru stisk"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_file_of_an_earlier_setup_is_used_again(hass: HomeAssistant) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        await _change_config(
            hass, entry, "      re1:\n        name: Relay 1\n",
            "      re1:\n        name: Garage light\n",
        )
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()

        entry = await _set_up(hass)
        assert hass.states.get("switch.sa2_012m_2b3c_garage_light") is not None
        await hass.config_entries.async_unload(entry.entry_id)


async def test_entities_of_the_version_before_the_file_are_removed_once(
    hass: HomeAssistant,
) -> None:
    from homeassistant.helpers import device_registry as dr, entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.epsnet.map_sources import entries_crc, serialize_entries

    entries = parse_pub_text(FREE_NAMES)
    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="CPU (127.0.0.1)",
        data={"name": "CPU", "host": "127.0.0.1", "port": 61682, "local_port": 61681,
              "scan_interval": 500,
              "map": {"entries": serialize_entries(entries), "crc": entries_crc(entries),
                      "source": "plc"}},
    )
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    old_device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{entry.entry_id}_runtime_40015382_01")},
        name="SA2-012M 2B3C",
    )

    def add(domain, key, device_id=None):
        return registry.async_get_or_create(
            domain, DOMAIN, f"{entry.entry_id}_{key}", config_entry=entry, device_id=device_id
        ).entity_id

    old_relay = add("switch", "io_0_2_3151_2b3c_relay_re1", old_device.id)
    old_light = add("light", "hall_light")
    variable = add("number", "var:HeatingSetpoint")
    metric = add("sensor", "average_read_duration_ms")

    with _patch_plc_with_a_program_layout(FREE_NAMES):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert registry.async_get(old_light) is None
        assert registry.async_get(old_relay) is None
        assert registry.async_get("light.sa2_012m_2b3c_relay_1").unique_id == (
            f"{entry.entry_id}_sa2-012m-1_re1")
        assert devices.async_get(old_device.id) is None
        # a variable is still the same entity, and so are the read statistics
        assert registry.async_get(variable) is not None
        assert registry.async_get(metric) is not None

        # only once: what the user removes from the file later is not swept away here
        left = add("switch", "something_else")
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert registry.async_get(left) is not None
        await hass.config_entries.async_unload(entry.entry_id)


async def test_loading_names_again_keeps_what_the_user_has_in_the_file(
    hass: HomeAssistant, tmp_path
) -> None:
    from tests.test_integration import _open_reimport_file_form, _patch_upload

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = await _config_text(hass, entry)
        # an edit that is not applied yet, with a comment
        edited = text.replace(
            "      re1:\n        name: Relay 1\n",
            "      re1:\n        name: Lamp  # not applied yet\n",
        )
        await hass.async_add_executor_job(path.write_text, edited, "utf-8")

        result = await _open_reimport_file_form(hass)
        with _patch_upload(FREE_NAMES, tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        await hass.async_block_till_done()

        text = await _config_text(hass, entry)
        assert "        name: Lamp  # not applied yet\n" in text
        assert "      channel: sa2-012m-1/re1\n" in text
        # the variables are in use; the edit still waits for the user
        # (the relay the program calls a lamp is a light now, by the file's rules)
        assert hass.states.get("light.sa2_012m_2b3c_relay_1").name == "SA2-012M 2B3C Relay 1"
        from homeassistant.helpers import entity_registry as er

        assert er.async_get(hass).async_get("number.cpu_heatingsetpoint") is not None
        await hass.config_entries.async_unload(entry.entry_id)


# -- the import: each input's and output's variable, command variables --------

COMMANDS = """
state_HALL_light_stairs Y B 1 .0 BOOL PUB_OUT
HALL_light_stairs R B 100 .0 BOOL PUB_INOUT
HALL_light_stairs_ON R B 101 .0 BOOL PUB_INOUT
HALL_light_stairs_OFF R B 101 .1 BOOL PUB_INOUT
HALL_light_stairs_TRIG R B 101 .2 BOOL PUB_INOUT
state_HALL_pump Y B 1 .1 BOOL PUB_OUT
HALL_pump_TRIG R B 102 .0 BOOL PUB_INOUT
state_HALL_fan Y B 1 .2 BOOL PUB_OUT
HALL_fan_ON R B 103 .0 BOOL PUB_INOUT
state_HALL_valve Y B 1 .3 BOOL PUB_OUT
HALL_valve_ON R B 104 .0 BOOL PUB_OUT
HALL_valve_OFF R B 104 .1 BOOL PUB_INOUT
state_DIM_light_table Y F 3 REAL PUB_OUT
DIM_light_table R F 200 REAL PUB_INOUT
DIM_light_table_ON R B 204 .0 BOOL PUB_INOUT
DIM_light_table_OFF R B 204 .1 BOOL PUB_INOUT
DIM_pir_hall X B 11 .0 BOOL PUB_OUT
DIM_magnet_door X B 11 .1 BOOL PUB_OUT
"""


def test_the_import_links_command_variables_by_the_exact_patterns():
    config = first_config(_house().program_layout, parse_pub_text(COMMANDS), "en")
    relays = config.modules[1]
    stairs = relays.channels["re1"]
    assert stairs.var == "state_HALL_light_stairs"
    # what it is shown as is left to the rules: the program calls it a light
    assert (stairs.ha_type, stairs.device_class, stairs.control) == (None, None, "commands")
    assert config.shown(stairs, "relay") == ("light", None)
    assert config.rules[0].match == "*light*"
    assert stairs.commands == {
        "on": "HALL_light_stairs_ON",
        "off": "HALL_light_stairs_OFF",
        "toggle": "HALL_light_stairs_TRIG",
    }
    # a toggle alone is enough; an "on" alone is not
    assert relays.channels["re2"].commands == {"toggle": "HALL_pump_TRIG"}
    assert (relays.channels["re3"].commands, relays.channels["re3"].control) == ({}, None)
    # a variable that cannot be written is no command
    assert relays.channels["re4"].commands == {}
    # nothing in the program at this relay: written directly, no variable
    assert (relays.channels["re5"].var, relays.channels["re5"].control) == (None, None)
    assert relays.var_prefix == "HALL"
    # inputs the program calls a motion sensor and a magnetic contact
    inputs = config.modules[2].channels
    assert (config.shown(inputs["in1"], "input"), config.shown(inputs["in2"], "input")) == (
        (None, "motion"), (None, "opening"))
    # a rule's `as:` acts only where it fits: "light" makes no input a light
    assert config.shown(replace(inputs["in1"], var="DIM_light_x"), "input") == (None, None)
    # a dimmer output also takes its level: the variable of its own name
    table = config.modules[2].channels["out1"]
    assert table.commands == {
        "on": "DIM_light_table_ON", "off": "DIM_light_table_OFF", "level": "DIM_light_table"}
    assert {v.name: (v.channel, v.linked_by) for v in config.linked}["DIM_light_table"] == (
        "da2-22m-1/out1", "pattern")
    # the relay's own copy of its state is no level: it stays with the other variables
    assert "HALL_light_stairs" in {v.name for v in config.other}
    assert "HALL_light_stairs_ON" not in {v.name for v in config.other}
    assert load_config(dump_config(config)) == config

    specs = _specs(build_file_catalog(config, _house()))
    light = specs["sa2-012m-1_re1"]
    assert (light.platform, light.on_command_name, light.toggle_command_name) == (
        "light", "HALL_light_stairs_ON", "HALL_light_stairs_TRIG")
    dimmer = specs["da2-22m-1_out1"]
    assert (dimmer.platform, dimmer.supports_brightness, dimmer.set_value_name) == (
        "light", True, "DIM_light_table")
    assert not dimmer.direct_output
    assert "var:HALL_light_stairs_ON" not in specs and "var:HALL_light_stairs" in specs


def test_names_loaded_later_change_no_name_or_assignment_made_by_hand():
    from custom_components.epsnet.config_edit import update_text
    from custom_components.epsnet.file_catalog import import_map

    layout = _house().program_layout
    text = dump_config(first_config(layout, (), "en"))
    text = text.replace(
        "      re1:\n        name: Relay 1\n",
        "      # the stairs, wired in 2019\n      re1:\n        name: Stairs\n"
        "        control: direct\n",
    ).replace(
        "      re2:\n        name: Relay 2\n",
        "      re2:\n        name: Pump\n        control: never\n",
    )
    before = load_config(text)
    after = import_map(before, layout, parse_pub_text(COMMANDS))
    stairs = after.modules[1].channels["re1"]
    # the name and the kind stay; the commands are found, the control the user set stays
    assert (stairs.name, stairs.ha_type, stairs.control) == ("Stairs", None, "direct")
    assert stairs.commands["on"] == "HALL_light_stairs_ON"
    pump = after.modules[1].channels["re2"]
    assert (pump.control, pump.commands) == ("never", {"toggle": "HALL_pump_TRIG"})

    new_text = update_text(text, after)
    assert load_config(new_text) == after
    assert (
        "      # the stairs, wired in 2019\n      re1:\n        name: Stairs\n"
        "        var: state_HALL_light_stairs\n        commands:\n"
        "          on: HALL_light_stairs_ON\n          off: HALL_light_stairs_OFF\n"
        "          toggle: HALL_light_stairs_TRIG\n        control: direct\n"
    ) in new_text
    assert "    name: SA2-012M 2B3C\n    var_prefix: HALL\n" in new_text

    # loaded once more: nothing to change, and commands set by hand stay
    by_hand = new_text.replace("          on: HALL_light_stairs_ON\n", "          on: HALL_fan_ON\n")
    by_hand = by_hand.replace(
        "    - var: HALL_fan_ON\n      address: R 103.0\n      type: BOOL\n", ""
    ).replace(
        "  linked:\n",
        "  linked:\n    - var: HALL_fan_ON\n      address: R 103.0\n      type: BOOL\n"
        "      channel: sa2-012m-1/re1\n      linked_by: hand\n",
    )
    again = import_map(load_config(by_hand), layout, parse_pub_text(COMMANDS))
    assert again.modules[1].channels["re1"].commands["on"] == "HALL_fan_ON"
    assert update_text(by_hand, again) == by_hand

    # names the program no longer has: the variables go
    cleared = import_map(after, layout, ())
    assert cleared.modules[1].channels["re1"].var is None
    assert "var" not in update_text(new_text, cleared).split("variables:")[0]


def test_a_layout_the_edits_cannot_follow_gives_the_file_written_anew():
    from custom_components.epsnet.config_edit import update_text
    from custom_components.epsnet.file_catalog import import_map

    layout = _house().program_layout
    config = first_config(layout, (), "en")
    text = dump_config(config).replace(
        "      re1:\n        name: Relay 1\n",
        "      re1: {name: Relay 1}\n",
    )
    assert load_config(text) == config
    after = import_map(config, layout, parse_pub_text(COMMANDS))
    assert update_text(text, after) == dump_config(after)


async def test_a_light_with_command_variables_presses_them(hass: HomeAssistant) -> None:
    written: list[tuple[str, object]] = []
    values = {"sa2-012m-1_re2": 0}

    async def _set_value(entry, value):
        written.append((entry.name, value))
        if entry.name == "HALL_pump_TRIG":
            values["sa2-012m-1_re2"] = 0 if values["sa2-012m-1_re2"] else 1

    async def _get_values(entries, *_a, **_k):
        return {e.name: values.get(e.name, 0) for e in entries}

    with _patch_plc_with_a_program_layout(COMMANDS), patch.multiple(
        _CLIENT,
        set_value=AsyncMock(side_effect=_set_value),
        get_values=AsyncMock(side_effect=_get_values),
    ):
        entry = await _set_up(hass)
        light = "light.sa2_012m_2b3c_relay_1"
        await hass.services.async_call("light", "turn_on", {"entity_id": light}, blocking=True)
        await hass.services.async_call("light", "turn_off", {"entity_id": light}, blocking=True)
        assert written == [("HALL_light_stairs_ON", True), ("HALL_light_stairs_OFF", True)]

        # a toggle flips the output: pressed only when the output is not as wanted
        pump = "switch.sa2_012m_2b3c_relay_2"
        await hass.services.async_call("switch", "turn_off", {"entity_id": pump}, blocking=True)
        assert len(written) == 2
        await hass.services.async_call("switch", "turn_on", {"entity_id": pump}, blocking=True)
        assert written[2:] == [("HALL_pump_TRIG", True)]
        await hass.services.async_call("switch", "turn_on", {"entity_id": pump}, blocking=True)
        assert len(written) == 3

        # a dimmer: on and off by its commands, a brightness into its level
        table = "light.da2_22m_3c4d_output_1"
        await hass.services.async_call(
            "light", "turn_on", {"entity_id": table, "brightness": 102}, blocking=True
        )
        assert written[3:] == [("DIM_light_table", 40.0)]
        await hass.config_entries.async_unload(entry.entry_id)


async def test_apply_removes_enables_and_renames_as_the_file_says(hass: HomeAssistant) -> None:
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        # what the user set on an entity in Home Assistant
        registry.async_update_entity("switch.sa2_012m_2b3c_relay_3", area_id="garage", icon="mdi:fan")
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = await _config_text(hass, entry)
        dimmer = text[text.index("    name: DA2-22M 3C4D\n"):text.index("\nvariables:")]
        changed = (
            # a module without inputs and outputs: every module of the PLC is in the file
            text.replace(dimmer, "    name: DA2-22M 3C4D\n    channels: {}\n")
            # an input taken out, one disabled, one renamed, one of another kind
            .replace("      sw12:\n        name: Front button 12\n", "")
            .replace("      sw11:\n        name: Front button 11\n",
                     "      sw11:\n        name: Front button 11\n        enabled: false\n")
            .replace("      re2:\n        name: Relay 2\n", "      re2:\n        name: Pump\n")
            .replace("      re3:\n        name: Relay 3\n",
                     "      re3:\n        name: Relay 3\n        ha_type: light\n")
            .replace("  rules:\n", "  rules:\n    - match: \"NoSuch*\"\n      unit: h\n")
        )
        await hass.async_add_executor_job(path.write_text, changed, "utf-8")
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        assert result["description_placeholders"] == {
            # changed: the renamed relay and the disabled front button
            "added": "0", "changed": "2", "renamed": "1", "removed": "7", "replaced": "1",
            "enabled": "0", "disabled": "1", "unused_rules": "1",
            "new_modules": "0", "replaced_modules": "0",
        }
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": True}
        )
        await hass.async_block_till_done()

        # gone from the file, gone from Home Assistant; the dimmer is a device without entities
        assert registry.async_get("binary_sensor.sa2_012m_2b3c_front_button_12") is None
        assert registry.async_get("light.da2_22m_3c4d_output_1") is None
        names = {d.name for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)}
        assert names == {"WSB2-40 1A2B", "SA2-012M 2B3C", "DA2-22M 3C4D"}
        assert registry.async_get("binary_sensor.sa2_012m_2b3c_front_button_11").disabled_by is (
            er.RegistryEntryDisabler.INTEGRATION)
        # renamed, with its entity ID, as the tick box asked
        assert registry.async_get("switch.sa2_012m_2b3c_relay_2") is None
        assert registry.async_get("switch.sa2_012m_2b3c_pump").original_name == "Pump"
        # another kind of entity is a new one; what the user set came along
        assert registry.async_get("switch.sa2_012m_2b3c_relay_3") is None
        light = registry.async_get("light.sa2_012m_2b3c_relay_3")
        assert (light.area_id, light.icon) == ("garage", "mdi:fan")

        # enabled again by the file
        await _change_config(hass, entry, "        enabled: false\n", "        enabled: true\n")
        assert registry.async_get("binary_sensor.sa2_012m_2b3c_front_button_11").disabled_by is None
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_two_naming_actions(hass: HomeAssistant) -> None:
    from homeassistant.helpers import entity_registry as er

    async def _name(action: str, confirm: dict | None = None, module: str = "all") -> dict:
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["menu_options"][:2] == ["apply_file", "names"]
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "names"}
        )
        assert result["menu_options"] == ["names_from_program", "names_generic"]
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": action}
        )
        if result.get("step_id") == "names_scope":
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"module": module}
            )
        if confirm is not None:
            result = await hass.config_entries.options.async_configure(result["flow_id"], confirm)
            await hass.async_block_till_done()
        return result

    with _patch_plc_with_a_program_layout(COMMANDS):
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        await _change_config(
            hass, entry, "        name: Relay 2\n", "        name: The pump  # behind the shed\n"
        )

        result = await _name("names_from_program")
        assert result["step_id"] == "names_from_program"
        # two modules, and the seven inputs and outputs the program names; one name was typed
        assert result["description_placeholders"]["count"] == "9"
        assert result["description_placeholders"]["typed"] == "1"
        changes = result["description_placeholders"]["changes"]
        assert "- SA2-012M 2B3C → HALL" in changes
        assert "- SA2-012M 2B3C The pump → HALL pump" in changes
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": True}
        )
        await hass.async_block_till_done()
        assert registry.async_get("light.hall_light_stairs").original_name == "light_stairs"
        # what the program has no name for keeps its name (and its ID)
        assert registry.async_get("switch.hall_relay_5") is not None
        text = await _config_text(hass, entry)
        assert "        name: pump\n        var: state_HALL_pump\n" in text

        # and back to the generic names; the entity IDs stay this time
        result = await _name("names_generic", {"rename_entity_ids": False})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert registry.async_get("light.hall_light_stairs").original_name == "Relay 1"
        assert "    name: SA2-012M 2B3C\n    var_prefix: HALL\n" in await _config_text(hass, entry)
        assert (await _name("names_generic"))["step_id"] == "names_nothing"

        # one module alone: the dimmer and its inputs and outputs
        result = await _name("names_from_program", module="da2-22m-1")
        assert result["description_placeholders"]["count"] == "4"
        assert "SA2-012M" not in result["description_placeholders"]["changes"]
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": False}
        )
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "    name: DIM\n" in text and "    name: SA2-012M 2B3C\n" in text

        # with edits waiting in the file the user applies them first
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = await _config_text(hass, entry)
        await hass.async_add_executor_job(
            path.write_text, text.replace("name: Relay 6", "name: Fan"), "utf-8"
        )
        assert (await _name("names_from_program"))["step_id"] == "names_unapplied"
        await hass.config_entries.async_unload(entry.entry_id)


# -- button events -----------------------------------------------------------


async def test_a_button_fires_the_events_the_file_switches_on(hass: HomeAssistant) -> None:
    from datetime import timedelta

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    values: dict[str, object] = {}

    async def _get_values(entries, *_a, **_k):
        return {e.name: values.get(e.name, 0) for e in entries}

    pub = "HALL_1_DOUBLE R W 300 UINT PUB_OUT\n"
    with _patch_plc_with_a_program_layout(pub), patch(
        f"{_CLIENT}.get_values", AsyncMock(side_effect=_get_values)
    ):
        entry = await _set_up(hass)
        # no event entity until the file asks for one
        assert not hass.states.async_entity_ids("event")
        button = "      up1:\n        name: Button 1 up\n"
        await _change_config(
            hass, entry, button,
            button + "        events:\n          single: scan\n          long: scan\n"
            "          double: {counter: HALL_1_DOUBLE}\n",
        )
        event = "event.wsb2_40_1a2b_button_1_up_presses"
        state = hass.states.get(event)
        assert state.attributes["event_types"] == ["single", "double", "long"]
        # the counter is the button's now: no entity of its own
        assert "var:HALL_1_DOUBLE" not in {
            spec.key for spec in hass.data[DOMAIN][entry.entry_id].catalog.entities}
        coordinator = hass.data[DOMAIN][entry.entry_id].coordinator

        async def _read(**changed) -> str | None:
            values.update(changed)
            await coordinator.async_refresh()
            await hass.async_block_till_done()
            return hass.states.get(event).attributes.get("event_type")

        button_state = "wsb2-40-1_up1"
        assert await _read() is None
        # pressed and released: a single press, fired at the release
        assert await _read(**{button_state: 1}) is None
        assert await _read(**{button_state: 0}) == "single"
        # held past the long-press time: a long press, and no single at the release
        await _read(**{button_state: 1})
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
        await hass.async_block_till_done()
        assert hass.states.get(event).attributes["event_type"] == "long"
        fired_at = hass.states.get(event).state
        assert await _read(**{button_state: 0}) == "long"
        assert hass.states.get(event).state == fired_at
        # the PLC program counted a double press; two more before the next read are one event
        assert await _read(HALL_1_DOUBLE=1) == "double"
        fired_at = hass.states.get(event).state
        await asyncio.sleep(0.005)  # the state is the time of the event, to the millisecond
        await _read(HALL_1_DOUBLE=3)
        assert hass.states.get(event).state != fired_at
        await hass.config_entries.async_unload(entry.entry_id)


def test_events_are_for_buttons_and_inputs_shown_as_buttons():
    text = EXAMPLE.replace("        device_class: door\n        inverted: true\n", "        events:\n          single: scan\n")
    assert "`events:` is only for a button" in _problems(text)[0][1]
    text = EXAMPLE.replace(
        "        device_class: door\n        inverted: true\n",
        "        device_class: button\n        events:\n          long: {counter: HALL_1_DOUBLE}\n",
    )
    specs = _specs(build_file_catalog(load_config(text), _house()))
    assert specs["da2-22m-1_in1_event"].events == (("long", "counter", "HALL_1_DOUBLE"),)
    # an input is not pressed by Home Assistant: only the wall switch's buttons are
    assert "da2-22m-1_in1_press" not in specs


async def test_names_loaded_again_are_used_only_after_a_confirmation(
    hass: HomeAssistant, tmp_path
) -> None:
    from homeassistant.helpers import entity_registry as er

    from tests.test_integration import _open_reimport_file_form, _patch_upload

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        registry = er.async_get(hass)
        before = await _config_text(hass, entry)
        result = await _open_reimport_file_form(hass)
        with _patch_upload(COMMANDS, tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        # the names are read, and what they change is said first: two of the other
        # variables get entities, and the outputs that get command variables change
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "reimport_done")
        assert result["description_placeholders"]["variables"] == "18"
        assert result["description_placeholders"]["added"] == "4"
        # a relay and the dimmer output get command variables, two inputs are
        # called a motion sensor and a contact; a relay called a light becomes one
        assert result["description_placeholders"]["changed"] == "4"
        assert result["description_placeholders"]["replaced"] == "1"
        # nothing has changed yet
        assert await _config_text(hass, entry) == before
        assert not entry.data["map"]["entries"]

        result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert "          on: HALL_light_stairs_ON\n" in await _config_text(hass, entry)
        assert registry.async_get("switch.sa2_012m_2b3c_relay_1") is None
        assert registry.async_get("light.sa2_012m_2b3c_relay_1") is not None
        await hass.config_entries.async_unload(entry.entry_id)


# -- rules --------------------------------------------------------------------

RULED = """
RoomTemp R W 300 INT PUB_INOUT
OutsideTemp R F 304 REAL PUB_OUT
HeatingMode R B 308 USINT PUB_INOUT
PumpState R B 309 USINT PUB_OUT
Schedule_End R L 312 TIME PUB_INOUT
Note R B 320 STRING[10] PUB_OUT
FlowPulse R B 340 .0 BOOL PUB_OUT
"""
RULES = """\
  rules:
    - match: RoomTemp
      unit: "°C"
      scale: 0.1
      precision: 1
      min: 5
      max: 30
      device: Heating
    - match: "*Temp"
      no_value: [-40.0, -400]
    - match: HeatingMode
      device: Heating
      choices:
        0: "Off"
        1: Auto
        2: Manual
    - match: PumpState
      choices:
        0: Stopped
        1: Running
    - match: "Schedule_*"
      ha_type: time
      end_of_day: true
    - match: Note
      text_encoding: cp852
    - match: FlowPulse
      fast: true
"""


def _ruled_config():
    text = dump_config(first_config(_house().program_layout, parse_pub_text(RULED), "en"))
    return load_config(text.replace("  rules:\n", RULES))


def test_rules_are_read_checked_and_written_back():
    config = _ruled_config()
    assert config.rule_properties("RoomTemp") == {
        "unit": "°C", "scale": 0.1, "precision": 1, "min": 5, "max": 30,
        "device": "Heating", "no_value": (-40.0, -400),
    }
    assert config.rules[2].properties["choices"] == {0: "Off", 1: "Auto", 2: "Manual"}
    assert load_config(dump_config(config)) == config

    def problem(old: str, new: str) -> str:
        return _problems(dump_config(config).replace(old, new))[0][1]

    assert "`scale` cannot be 0" in problem("scale: 0.1", "scale: 0")
    assert "`precision` is 0 to 6" in problem("precision: 1", "precision: 9")
    assert "`min` must be a number" in problem("min: 5", "min: low")
    assert "a choice is `<whole number>: <text>`" in problem("        1: Auto", "        auto: Auto")
    assert "two choices have the same text" in problem("        1: Auto", "        1: Manual")
    assert "is not a text encoding" in problem("cp852", "klingon")
    assert "`no_value` is a number or a list" in problem("[-40.0, -400]", "[none]")
    assert "`fast` must be true or false" in problem("fast: true", "fast: often")


def test_rules_shape_the_entities_of_variables():
    catalog = build_file_catalog(_ruled_config(), _house())
    specs = _specs(catalog)
    room = specs["var:RoomTemp"]
    assert (room.platform, room.native_unit_of_measurement, room.scale, room.precision) == (
        "number", "°C", 0.1, 1)
    assert (room.min_value, room.max_value, room.no_value) == (5, 30, (-40.0, -400))
    # a device of the user's own, made by naming it
    assert room.device_key == specs["var:HeatingMode"].device_key == "device:heating"
    assert catalog.devices_by_key["device:heating"].name == "Heating"
    assert specs["var:OutsideTemp"].device_key == "program-variables"
    # texts for whole numbers: chosen when the variable can be written, shown otherwise
    assert (specs["var:HeatingMode"].platform, specs["var:HeatingMode"].choices) == (
        "select", ((0, "Off"), (1, "Auto"), (2, "Manual")))
    assert specs["var:PumpState"].platform == "sensor"
    assert (specs["var:Schedule_End"].platform, specs["var:Schedule_End"].end_of_day) == (
        "time", True)
    assert catalog.entries_by_name["Note"].text_encoding == "cp852"
    # without a rule: what the file's settings say, for every text
    text = dump_config(_ruled_config()).replace("    - match: Note\n      text_encoding: cp852\n", "")
    assert build_file_catalog(load_config(text), _house()).entries_by_name[
        "Note"].text_encoding is None
    whole = build_file_catalog(
        load_config(text.replace("text_encoding: auto", "text_encoding: windows-1252")), _house())
    assert whole.entries_by_name["Note"].text_encoding == "windows-1252"
    assert specs["var:FlowPulse"].fast and not specs["var:PumpState"].fast


def test_texts_are_utf8_when_they_can_be_else_central_european():
    from custom_components.epsnet.epsnet_udp import _decode_value
    from custom_components.epsnet.models import PubEntry

    def text(raw: bytes, encoding: str | None = None) -> str:
        entry = PubEntry("T", "R", "B", 0, None, "STRING[10]", "PUB_OUT", 0, text_encoding=encoding)
        return _decode_value(entry, raw.ljust(11, b"\x00"))

    assert text("čidlo".encode("utf-8")) == "čidlo"
    assert text("čidlo".encode("cp1250")) == "čidlo"
    assert text("čidlo".encode("cp852"), "cp852") == "čidlo"


async def test_ruled_variables_in_home_assistant(hass: HomeAssistant) -> None:
    from custom_components.epsnet import fast_lane_entries
    from tests.test_integration import _enable

    values = {"RoomTemp": 215, "OutsideTemp": -40.0, "HeatingMode": 1, "PumpState": 7,
              "Schedule_End": 86_400_000}
    written: list[tuple[str, object]] = []

    async def _get_values(entries, *_a, **_k):
        return {e.name: values.get(e.name, 0) for e in entries}

    async def _set_value(entry, value):
        written.append((entry.name, value))

    with _patch_plc_with_a_program_layout(RULED), patch.multiple(
        _CLIENT,
        get_values=AsyncMock(side_effect=_get_values),
        set_value=AsyncMock(side_effect=_set_value),
    ):
        entry = await _set_up(hass)
        await _change_config(hass, entry, "  rules:\n", RULES)
        await _enable(
            hass, entry, "number.cpu_roomtemp", "sensor.cpu_outsidetemp",
            "select.heating_heatingmode", "sensor.cpu_pumpstate", "time.cpu_schedule_end",
            "binary_sensor.cpu_flowpulse",
        )
        # the entity ID is the one made at setup, when the variable was on the PLC's device
        room = hass.states.get("number.cpu_roomtemp")
        assert room.name == "Heating RoomTemp"
        assert (room.state, room.attributes["unit_of_measurement"]) == ("21.5", "°C")
        assert (room.attributes["min"], room.attributes["max"], room.attributes["step"]) == (
            5, 30, 0.1)
        # -40 means that no sensor is connected
        assert hass.states.get("sensor.cpu_outsidetemp").state == "unknown"
        mode = hass.states.get("select.heating_heatingmode")
        assert (mode.state, mode.attributes["options"]) == ("Auto", ["Off", "Auto", "Manual"])
        # a number the file has no text for
        assert hass.states.get("sensor.cpu_pumpstate").state == "unknown"
        assert hass.states.get("time.cpu_schedule_end").state == "23:59:59"

        await hass.services.async_call(
            "number", "set_value", {"entity_id": "number.cpu_roomtemp", "value": 22.5},
            blocking=True)
        await hass.services.async_call(
            "select", "select_option",
            {"entity_id": "select.heating_heatingmode", "option": "Manual"}, blocking=True)
        await hass.services.async_call(
            "time", "set_value", {"entity_id": "time.cpu_schedule_end", "time": "23:59:59"},
            blocking=True)
        await hass.services.async_call(
            "time", "set_value", {"entity_id": "time.cpu_schedule_end", "time": "22:00:00"},
            blocking=True)
        assert written == [
            ("RoomTemp", 225), ("HeatingMode", 2),
            ("Schedule_End", 86_400_000), ("Schedule_End", 79_200_000),
        ]
        runtime = hass.data[DOMAIN][entry.entry_id]
        # read on the fast lane once its entity is enabled
        assert "FlowPulse" in {e.name for e in runtime.coordinator._fast_entries}
        # enabled in Home Assistant, so the file says it too
        flow = load_config(await _config_text(hass, entry))
        assert {v.name: v.enabled for v in flow.variables}["FlowPulse"] is True
        assert "FlowPulse" in {e.name for e in fast_lane_entries(runtime.catalog)}
        await hass.config_entries.async_unload(entry.entry_id)


# -- what a thing is in Home Assistant: ha_type and device_class ---------------


def test_the_device_classes_are_home_assistants_own():
    """The file takes Home Assistant's names; the lists follow its own."""
    from homeassistant.components.binary_sensor import BinarySensorDeviceClass
    from homeassistant.components.event import EventDeviceClass
    from homeassistant.components.number import NumberDeviceClass
    from homeassistant.components.sensor import SensorDeviceClass
    from homeassistant.components.switch import SwitchDeviceClass

    from custom_components.epsnet import config_file

    def names(classes) -> set[str]:
        return {item.value for item in classes}

    assert set(config_file.BINARY_SENSOR_CLASSES) == names(BinarySensorDeviceClass)
    # a number that is shown is a sensor, one that is set a number: both know the class
    assert set(config_file.NUMBER_CLASSES) == names(NumberDeviceClass)
    assert set(config_file.NUMBER_CLASSES) <= names(SensorDeviceClass)
    assert set(config_file.SWITCH_CLASSES) == names(SwitchDeviceClass)
    assert config_file.BUTTON_CLASS in names(EventDeviceClass)


def test_an_input_or_output_takes_only_what_fits_it():
    def problem(old: str, new: str) -> str:
        return _problems(EXAMPLE.replace(old, new))[0][1]

    relay = "        ha_type: light\n"
    assert "a light has no device class" in problem(relay, relay + "        device_class: outlet\n")
    assert "`device_class: motion` is not possible here (possible: outlet, switch)" in problem(
        relay, "        device_class: motion\n")
    door = "        device_class: door\n"
    assert "`in1` cannot be another type of entity" in problem(door, "        ha_type: light\n")
    # the long list is Home Assistant's; a few of it are named
    assert "one of Home Assistant's device classes, such as motion, opening" in problem(
        door, "        device_class: contact\n")
    assert "`temperature` has no device class to choose" in problem(
        "      up1:\n",
        "      temperature:\n        name: Temperature\n        device_class: humidity\n      up1:\n")
    # in a rule: any class of any entity, and the four types
    rule = "      ha_type: time\n"
    assert "possible: switch, light, number, time" in problem(rule, "      ha_type: sensor\n")
    assert "`device_class: time_of_day` is not possible here" in problem(
        rule, "      device_class: time_of_day\n")
    for device_class in ("temperature", "opening", "outlet", "button"):
        load_config(EXAMPLE.replace(rule, f"      device_class: {device_class}\n"))


def test_its_own_key_comes_before_a_rule():
    config = load_config(EXAMPLE)
    relay = replace(config.modules[0].channels["re1"], ha_type=None, var="Hall_lamp_socket")
    rules = (Rule("*lamp*", {"ha_type": "light"}), Rule("*socket*", {"device_class": "outlet"}))
    config = replace(config, rules=rules)
    # a light has no class, whatever a rule says
    assert config.shown(relay, "relay") == ("light", None)
    assert config.shown(replace(relay, ha_type="switch"), "relay") == ("switch", "outlet")
    # its own class of a switch: no light by a rule then
    assert config.shown(replace(relay, device_class="switch"), "relay") == (None, "switch")
    # a class that is none of an input's or a relay's is not taken from a rule
    config = replace(config, rules=(Rule("*", {"device_class": "temperature", "ha_type": "time"}),))
    assert config.shown(relay, "relay") == (None, None)
    assert config.shown(relay, "input") == (None, None)


CLASSED = """
RoomTemp R W 300 INT PUB_INOUT
OutsideTemp R F 304 REAL PUB_OUT
Humidity R F 308 REAL PUB_OUT
EnergyTotal R F 312 REAL PUB_OUT
Pressure R F 316 REAL PUB_OUT
BoilerMode R B 320 USINT PUB_OUT
LeakDetected R B 340 .0 BOOL PUB_OUT
PumpSocket R B 340 .1 BOOL PUB_INOUT
Delay R L 344 TIME PUB_INOUT
"""
CLASS_RULES = """\
  rules:
    - match: "*Temp"
      device_class: temperature
    - match: RoomTemp
      scale: 0.1
    - match: Humidity
      device_class: humidity
    - match: EnergyTotal
      device_class: energy
      unit: kWh
    - match: Pressure
      device_class: pressure
      unit: hPa
    - match: BoilerMode
      device_class: temperature
      choices:
        0: "Off"
        1: "On"
    - match: LeakDetected
      device_class: moisture
    - match: PumpSocket
      device_class: outlet
    - match: Delay
      device_class: temperature
"""


def _classed_config():
    text = dump_config(first_config(_house().program_layout, parse_pub_text(CLASSED), "en"))
    return load_config(text.replace("  rules:\n", CLASS_RULES))


def test_a_rule_gives_a_variable_its_device_class():
    specs = _specs(build_file_catalog(_classed_config(), _house()))

    def of(name: str) -> tuple:
        spec = specs[f"var:{name}"]
        return spec.platform, spec.device_class, spec.native_unit_of_measurement

    # a number that can be set and one that is shown; the unit follows the class
    assert of("RoomTemp") == ("number", "temperature", "°C")
    assert of("OutsideTemp") == ("sensor", "temperature", "°C")
    assert of("Humidity") == ("sensor", "humidity", "%")
    # the unit a rule gives stays
    assert of("EnergyTotal") == ("sensor", "energy", "kWh")
    assert of("Pressure") == ("sensor", "pressure", "hPa")
    # an on/off value: the same word is a class of its own there
    assert of("LeakDetected") == ("binary_sensor", "moisture", None)
    assert of("PumpSocket") == ("switch", "outlet", None)
    # where the entity has no such class the rule does nothing: texts for
    # values, a duration, and a class of numbers on an on/off value
    assert of("BoilerMode") == ("sensor", None, None)
    assert of("Delay") == ("number", None, None)
    moved = replace(
        _classed_config(), rules=(Rule("LeakDetected", {"device_class": "temperature"}),))
    assert _specs(build_file_catalog(moved, _house()))["var:LeakDetected"].device_class is None


async def test_classed_variables_in_home_assistant(hass: HomeAssistant) -> None:
    from tests.test_integration import _enable

    values = {"RoomTemp": 215, "OutsideTemp": -3.5, "Humidity": 61.0, "EnergyTotal": 1234.5,
              "Pressure": 1013.0, "LeakDetected": True, "PumpSocket": False}

    async def _get_values(entries, *_a, **_k):
        return {e.name: values.get(e.name, 0) for e in entries}

    with _patch_plc_with_a_program_layout(CLASSED), patch(
        f"{_CLIENT}.get_values", AsyncMock(side_effect=_get_values)
    ):
        entry = await _set_up(hass)
        await _change_config(hass, entry, "  rules:\n", CLASS_RULES)
        await _enable(
            hass, entry, "number.cpu_roomtemp", "sensor.cpu_outsidetemp", "sensor.cpu_humidity",
            "sensor.cpu_energytotal", "sensor.cpu_pressure", "binary_sensor.cpu_leakdetected",
            "switch.cpu_pumpsocket",
        )

        def shown(entity_id: str) -> tuple:
            state = hass.states.get(entity_id)
            return (
                state.state,
                state.attributes.get("device_class"),
                state.attributes.get("unit_of_measurement"),
                state.attributes.get("state_class"),
            )

        assert shown("number.cpu_roomtemp") == ("21.5", "temperature", "°C", None)
        assert shown("sensor.cpu_outsidetemp") == ("-3.5", "temperature", "°C", "measurement")
        assert shown("sensor.cpu_humidity") == ("61.0", "humidity", "%", "measurement")
        # a meter's reading is a total, which is what the energy dashboard takes
        assert shown("sensor.cpu_energytotal") == ("1234.5", "energy", "kWh", "total_increasing")
        assert shown("sensor.cpu_pressure") == ("1013.0", "pressure", "hPa", "measurement")
        assert shown("binary_sensor.cpu_leakdetected")[:2] == ("on", "moisture")
        assert shown("switch.cpu_pumpsocket")[:2] == ("off", "outlet")
        await hass.config_entries.async_unload(entry.entry_id)


# -- modules added to the PLC, and replaced ones ---------------------------------


def test_the_file_follows_the_modules_of_the_plc():
    from custom_components.epsnet.config_edit import update_text
    from custom_components.epsnet.file_catalog import reconcile_modules

    layout = _house().program_layout
    whole = first_config(layout, (), "en")
    assert reconcile_modules(whole, layout, "en").config is whole

    # the file knows the wall switch and a relay module with another address
    text = dump_config(whole)
    text = text[:text.index("  - id: da2-22m-1")] + text[text.index("\nvariables:"):]
    text = text.replace("cib_address: 2B3C", "cib_address: 0BAD  # replaced in May")
    text = text.replace("    name: SA2-012M 2B3C\n", "    name: Garage relays\n")
    before = load_config(text)
    changes = reconcile_modules(before, layout, "cs")
    # one relay module gone and one new: it was replaced, and keeps its id and names
    assert changes.replaced == (("sa2-012m-1", "0BAD", "2B3C"),)
    relays = changes.config.modules[1]
    assert (relays.id, relays.cib_address, relays.name) == ("sa2-012m-1", "2B3C", "Garage relays")
    # the dimmer is new: added with generic names in the language of now
    assert changes.added == ("da2-22m-1",)
    assert changes.config.modules[2].channels["out1"].name == "Výstup 1"

    new_text = update_text(text, changes.config)
    assert load_config(new_text) == changes.config
    assert "    name: Garage relays\n" in new_text and "    cib_address: 2B3C\n" in new_text
    assert new_text.index("  - id: da2-22m-1") < new_text.index("\nvariables:")

    # two relay modules gone and two new: nothing says which replaced which
    program = _master(
        lines=((MASTER, 3128, 0, 2, 0), (DEVICE, 3151, 0x0001, 2, 2), (DEVICE, 3151, 0x0002, 2, 2)),
        conv_in=bytes([0x94, 0x02, 0x02]),
        conv_out=bytes([0x02, 0x02]),
    )
    two = first_config(_layout(program), (), "en")
    other = _master(
        lines=((MASTER, 3128, 0, 2, 0), (DEVICE, 3151, 0x0003, 2, 2), (DEVICE, 3151, 0x0004, 2, 2)),
        conv_in=bytes([0x94, 0x02, 0x02]),
        conv_out=bytes([0x02, 0x02]),
    )
    changes = reconcile_modules(two, _layout(other), "en")
    assert changes.replaced == () and changes.added == ("sa2-012m-3", "sa2-012m-4")


async def test_a_module_new_in_the_plc_is_added_by_applying(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        issues = ir.async_get(hass)
        issue_id = f"modules_not_in_file_{entry.entry_id}"
        assert issues.async_get_issue(DOMAIN, issue_id) is None
        # as if the dimmer had been put on the bus after the file was written
        text = await _config_text(hass, entry)
        dimmer = text[text.index("  - id: da2-22m-1"):text.index("\nvariables:")]
        await _change_config(hass, entry, dimmer, "")
        # (applying put it back at once: every module of the PLC is in the file)
        assert "  - id: da2-22m-1" in await _config_text(hass, entry)

        from custom_components.epsnet.config_store import async_save_applied

        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        without = text.replace(dimmer, "")
        await hass.async_add_executor_job(path.write_text, without, "utf-8")
        await async_save_applied(hass, entry, without)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get("light.da2_22m_3c4d_output_1").state == "unavailable"
        issue = issues.async_get_issue(DOMAIN, issue_id)
        assert issue.translation_placeholders == {"count": "1", "modules": "DA2-22M 3C4D"}

        # the file is what is applied, yet applying has something to do
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "apply_file"}
        )
        assert result["step_id"] == "apply_confirm"
        assert result["description_placeholders"]["new_modules"] == "1"
        assert result["description_placeholders"]["added"] == "6"
        await hass.config_entries.options.async_configure(result["flow_id"], {})
        await hass.async_block_till_done()
        assert hass.states.get("light.da2_22m_3c4d_output_1").state == "off"
        assert "  - id: da2-22m-1" in await _config_text(hass, entry)
        assert issues.async_get_issue(DOMAIN, issue_id) is None
        await hass.config_entries.async_unload(entry.entry_id)


# -- the program's variables as entities -------------------------------------


def _variable_specs(pub: str) -> dict:
    inventory = _house()
    config = first_config(inventory.program_layout, parse_pub_text(pub), "en")
    return {
        spec.key: (spec.platform, spec.set_value_name, spec.variable_kind, spec.enabled_by_default)
        for spec in build_file_catalog(config, inventory).entities
        if spec.variable
    }


def test_variables_nothing_uses_wait_as_disabled_entities():
    assert _variable_specs(
        """
PartyMode R B 300 .2 BOOL PUB_INOUT
AlarmActive R B 300 .3 BOOL PUB_OUT
Setpoint R F 200 REAL PUB_INOUT
Counter R W 310 UINT PUB_OUT
SpareInput X B 60 .0 BOOL PUB_INOUT
"""
    ) == {
        "var:PartyMode": ("switch", "PartyMode", None, False),
        "var:AlarmActive": ("binary_sensor", None, None, False),
        "var:Setpoint": ("number", "Setpoint", None, False),
        "var:Counter": ("sensor", None, None, False),
        # outside the program's memory a variable is only shown
        "var:SpareInput": ("binary_sensor", None, None, False),
    }


def test_far_addresses_and_texts_too_long_for_one_read_are_left_out():
    assert set(
        _variable_specs(
            """
LongText R B 500 STRING[255] PUB_OUT
FarFlag R B 70000 .0 BOOL PUB_INOUT
LastWord R W 65535 UINT PUB_INOUT
LastByte R B 65535 USINT PUB_INOUT
"""
        )
    ) == {"var:LastByte"}


def test_time_date_and_text_variables_each_get_one_entity():
    assert _variable_specs(
        """
StairsDelay R L 400 TIME PUB_INOUT
PumpRunTime R L 404 TIME PUB_OUT
WakeUp R L 408 TOD PUB_INOUT
FilterChanged R D 416 DATE PUB_INOUT
LastAlarm R D 424 DT PUB_INOUT
BootTime R D 432 DT PUB_OUT
LastAlarmText R B 500 STRING[20] PUB_INOUT
"""
    ) == {
        # a TIME is a duration unless a rule says it is a time of day
        "var:StairsDelay": ("number", "StairsDelay", "duration", False),
        "var:PumpRunTime": ("sensor", None, "duration", False),
        "var:WakeUp": ("time", "WakeUp", "time_of_day", False),
        "var:FilterChanged": ("date", "FilterChanged", "date", False),
        "var:LastAlarm": ("datetime", "LastAlarm", "date_time", False),
        "var:BootTime": ("sensor", None, "date_time", False),
        # a text is only shown
        "var:LastAlarmText": ("sensor", None, "text", False),
    }


def test_time_date_and_text_lines_as_the_vendors_tool_writes_them():
    """Type names, storage letters and sizes of a .pub built by the PLC's own tool."""
    entries = parse_pub_text(
        """
v_time R L 15 TIME PUB_INOUT
v_tod R L 23 TOD PUB_INOUT
v_date R D 27 DATE PUB_INOUT
v_dt R D 35 DT PUB_INOUT
v_str R B 43 STRING[20] PUB_INOUT
v_str_default R B 64 STRING[80] PUB_INOUT
v_lreal R D 145 LREAL PUB_INOUT
e_tod R L 153 TOD PUB_INOUT
"""
    )
    # each variable ends where the next one starts
    assert [(e.address, e.byte_size) for e in entries] == [
        (15, 4), (23, 4), (27, 8), (35, 8), (43, 21), (64, 81), (145, 8), (153, 4)
    ]


def as_version_1(text: str) -> str:
    """A text of this version, laid out as the integration writes it, as version 1 had it."""
    lists = {
        "find_commands": "attach", "custom": "own", "io": "inputs_outputs",
        "linked": "attached", "other": "free",
    }
    out = []
    under = ""  # the key of `variables:` the line is under
    for line in text.split("\n"):
        if line.startswith("version: 3"):
            line = line.replace("3", "1", 1)
        elif found := re.match(r"\s+(ha_type|device_class): (\w+)$", line):
            old = {"number": "duration", "time": "time_of_day", "opening": "contact"}
            line = line.replace(found.group(0).strip(), f"as: {old.get(found.group(2), found.group(2))}")
        elif line.startswith("    var_prefix:"):
            line = line.replace("var_prefix", "program_name", 1)
        elif line.startswith("        var:"):
            line = line.replace("var", "program_name", 1)
        elif found := re.match(r"  (\w+):", line):
            under = found.group(1)
            if under in lists:
                line = f"  {lists[under]}{line[2 + len(under):]}"
        elif line.startswith("      channel:"):
            line = line.replace("channel", "used_by", 1)
        elif line.startswith("      linked_by:"):
            line = line.replace("linked_by", "by", 1)
        elif under == "rules" and line.strip() == "access: read_only":
            line = line.replace("read_only", "never_write", 1)
        out.append(line)
    return "\n".join(out)


# A version 1 file written by hand in places: another indentation, a key in
# quotes, groups on one line, and the renamed words where they are no keys.
VERSION_1 = """\
# my house
version: 1   # the first format
settings:
  text_encoding: auto
modules:
- id: sa2-012m-1          # the dash under the key
  type: SA2-012M
  cib_address: 2B3C
  name: by hand           # `by` and `own` in a name stay
  "program_name": GARAGE
  channels:
    re1: {name: Garage light, program_name: garage_light, commands: {on: garage_light_ON, off: garage_light_OFF}}
    re2:
        name: program_name   # the name, not the key
        program_name: state_x
        as: light   # as it is
    re3: {name: as, as: outlet}
variables:
    attach:
        strip: [state_]
        patterns: []
    own: []
    rules:
    - match: "*_setpoint"
      access: never_write   # shown only
    - match: never_write
      unit: by
    - {match: "*_start", as: time_of_day}
    - match: "*magnet*"
      as: contact
    inputs_outputs:
    - var: state_x
      address: Y 1.1
      type: BOOL
      used_by: sa2-012m-1/re2
    attached:
    - {var: garage_light_ON, address: R 100.0, type: BOOL, used_by: sa2-012m-1/re1, by: pattern}
    - var: garage_light_OFF
      address: R 100.1
      type: BOOL
      by: hand
      used_by: sa2-012m-1/re1
    free:
    - var: by
      address: R 120
      type: REAL
"""
MIGRATED = """\
# my house
version: 3   # the first format
settings:
  text_encoding: auto
modules:
- id: sa2-012m-1          # the dash under the key
  type: SA2-012M
  cib_address: 2B3C
  name: by hand           # `by` and `own` in a name stay
  "var_prefix": GARAGE
  channels:
    re1: {name: Garage light, var: garage_light, commands: {on: garage_light_ON, off: garage_light_OFF}}
    re2:
        name: program_name   # the name, not the key
        var: state_x
        ha_type: light   # as it is
    re3: {name: as, device_class: outlet}
variables:
    find_commands:
        strip: [state_]
        patterns: []
    custom: []
    rules:
    - match: "*_setpoint"
      access: read_only   # shown only
    - match: never_write
      unit: by
    - {match: "*_start", ha_type: time}
    - match: "*magnet*"
      device_class: opening
    io:
    - var: state_x
      address: Y 1.1
      type: BOOL
      channel: sa2-012m-1/re2
    linked:
    - {var: garage_light_ON, address: R 100.0, type: BOOL, channel: sa2-012m-1/re1, linked_by: pattern}
    - var: garage_light_OFF
      address: R 100.1
      type: BOOL
      linked_by: hand
      channel: sa2-012m-1/re1
    other:
    - var: by
      address: R 120
      type: REAL
"""


def test_a_version_1_file_reads_as_this_version():
    assert migrate_text(VERSION_1) == MIGRATED
    config = load_config(VERSION_1)
    assert config == load_config(MIGRATED)
    relays = config.modules[0]
    assert (relays.var_prefix, relays.channels["re1"].var, relays.channels["re2"].name) == (
        "GARAGE", "garage_light", "program_name")
    assert [(v.name, v.channel, v.linked_by) for v in config.linked] == [
        ("garage_light_ON", "sa2-012m-1/re1", "pattern"),
        ("garage_light_OFF", "sa2-012m-1/re1", "hand"),
    ]
    assert config.rule_properties("boiler_setpoint") == {"access": "read_only"}
    assert config.rule_properties("never_write") == {"unit": "by"}
    assert config.rule_properties("x_start") == {"ha_type": "time"}
    assert config.rule_properties("magnet_1") == {"device_class": "opening"}
    assert (relays.channels["re2"].ha_type, relays.channels["re3"].device_class) == ("light", "outlet")
    # the lines of a file edited on Windows end otherwise, and stay so
    assert migrate_text(VERSION_1.replace("\n", "\r\n")) == MIGRATED.replace("\n", "\r\n")
    # as the integration writes it: every line of version 1 comes back
    old = as_version_1(EXAMPLE)
    for word in ("version: 1", "program_name: GARAGE", "program_name: garage_light", "  attach:",
                 "  own:", "  inputs_outputs:", "  attached:", "  free:", "used_by: sa2-012m-1/re1",
                 "      by: pattern", "access: never_write"):
        assert word in old, word
    assert migrate_text(old) == EXAMPLE
    assert load_config(old) == load_config(EXAMPLE)


def test_a_version_2_file_reads_as_this_version():
    """Version 2 said what a thing is under `as:`, partly in words of its own."""
    old = (
        MIGRATED.replace("version: 3 ", "version: 2 ")
        .replace("ha_type: light   #", "as: light   #")
        .replace("device_class: outlet}", "as: outlet}")
        .replace("ha_type: time}", "as: time_of_day}")
        .replace("device_class: opening", "as: contact")
    )
    assert "ha_type" not in old and "device_class" not in old
    assert migrate_text(old) == MIGRATED
    assert load_config(old) == load_config(MIGRATED)
    # every word version 2 had, on an input and in a rule
    words = {
        "switch": "ha_type: switch", "light": "ha_type: light", "duration": "ha_type: number",
        "time_of_day": "ha_type: time", "outlet": "device_class: outlet",
        "button": "device_class: button", "motion": "device_class: motion",
        "door": "device_class: door", "window": "device_class: window",
        "contact": "device_class: opening", "garage_door": "device_class: garage_door",
        "occupancy": "device_class: occupancy", "smoke": "device_class: smoke",
        "moisture": "device_class: moisture",
    }
    for word, new in words.items():
        rule = f"version: 2\nvariables:\n  rules:\n    - match: x\n      as: {word}\n"
        assert migrate_text(rule) == rule.replace("version: 2", "version: 3").replace(f"as: {word}", new)
        assert load_config(rule).rules[0].properties == dict([new.split(": ")])


def test_only_a_file_of_an_earlier_version_is_changed():
    assert migrate_text(EXAMPLE) == EXAMPLE
    assert migrate_text(MIGRATED) == MIGRATED
    # this version with a word of version 1: the reader names it, nothing renames it
    mixed = EXAMPLE.replace("      linked_by: pattern\n", "      by: pattern\n", 1)
    assert migrate_text(mixed) == mixed
    assert any("`by` is not a key here" in message for _, message in _problems(mixed))
    # not YAML: left alone, and the reader says where
    broken = VERSION_1.replace("patterns: []", "patterns: [")
    assert migrate_text(broken) == broken
    assert "not valid YAML" in _problems(broken)[0][1]
    # no version, another version
    assert migrate_text("modules: []\n") == "modules: []\n"
    assert migrate_text(VERSION_1.replace("version: 1 ", "version: 3 ")) == VERSION_1.replace(
        "version: 1 ", "version: 3 ")
    assert any("`as` is not a key here" in message for _, message in _problems(
        EXAMPLE.replace("        ha_type: light\n", "        as: light\n", 1)))


def test_a_counter_a_button_uses_is_linked_to_it():
    from custom_components.epsnet.config_edit import update_text

    text = EXAMPLE.replace(
        "  custom:\n    - var: HALL_1_DOUBLE\n      address: R 2040\n      type: UINT\n",
        "  custom: []\n",
    ).replace(
        "  other:\n",
        "  other:\n    - var: HALL_1_DOUBLE\n      address: R 2040\n      type: UINT\n",
    )
    config = load_config(text)
    linked = link_used(config)
    found = {v.name: (v.channel, v.linked_by) for v in linked.linked}
    assert found["HALL_1_DOUBLE"] == ("wsb2-40-1/up1", "hand")
    assert "HALL_1_DOUBLE" not in {v.name for v in linked.other}
    assert link_used(linked) == linked
    assert load_config(update_text(text, linked)) == linked


# -- names of another program: nothing is written through them ----------------

def _states_by_key(hass: HomeAssistant, entry) -> dict[str, tuple[object, str]]:
    """Every entity that has a state: (what it is made from, the state), by its key."""
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    found = {}
    for spec in hass.data[DOMAIN][entry.entry_id].catalog.entities:
        entity_id = registry.async_get_entity_id(
            spec.platform, DOMAIN, f"{entry.entry_id}_{spec.key}"
        )
        state = hass.states.get(entity_id) if entity_id else None
        if state is not None:
            found[spec.key] = (spec, state.state)
    return found


def _unavailable(hass: HomeAssistant, entry) -> set[str]:
    return {
        key for key, (_, state) in _states_by_key(hass, entry).items() if state == "unavailable"
    }


async def test_nothing_is_written_through_names_of_another_program(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir

    from custom_components.epsnet.program_watch import ProgramWatcher, names_issue_id

    checksum = AsyncMock(return_value=0x1111)
    with _patch_plc_with_a_program_layout(COMMANDS), patch(
        "custom_components.epsnet.program_watch.read_program_checksum", checksum
    ):
        entry = await _set_up(hass)
        assert entry.data["map"]["program_checksum"] == 0x1111
        runtime = hass.data[DOMAIN][entry.entry_id]
        before = _states_by_key(hass, entry)
        by_names = {
            key for key, (spec, _) in before.items()
            if spec.on_command_name or spec.off_command_name
            or spec.toggle_command_name or spec.set_value_name
        }
        # relays and a dimmer output with command variables; and beside them
        # inputs, and outputs that are written into directly
        assert {before[key][0].platform for key in by_names} >= {"light", "switch"}
        assert any(spec.direct_output for key, (spec, _) in before.items() if key not in by_names)
        assert not _unavailable(hass, entry)

        # a new program is sent: seen at the next read of its checksum
        runtime.coordinator.program_seen(0x2222)
        ProgramWatcher(
            hass, entry, runtime.client, runtime.coordinator, runtime.catalog
        ).check_names(0x2222)
        await hass.async_block_till_done()
        assert _unavailable(hass, entry) == by_names
        issue_id = names_issue_id(entry.entry_id, 0x2222)
        assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

        # the same after a start of Home Assistant: read before anything is set up
        checksum.return_value = 0x2222
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert _unavailable(hass, entry) == by_names

        # the user says the names fit the new program too
        manager = hass.data["repairs"]["flow_manager"]
        result = await manager.async_init(DOMAIN, data={"issue_id": issue_id})
        result = await manager.async_configure(result["flow_id"], {"next_step_id": "keep"})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert entry.data["map"]["program_checksum"] == 0x2222
        assert not _unavailable(hass, entry)

        # the program before is sent again: the names are confirmed for the other one
        runtime = hass.data[DOMAIN][entry.entry_id]
        runtime.coordinator.program_seen(0x1111)
        await hass.async_block_till_done()
        assert _unavailable(hass, entry) == by_names

        # the names are loaded again and are the same: the entry is left
        # running, and its entities may write again
        checksum.return_value = 0x1111
        ProgramWatcher(
            hass, entry, runtime.client, runtime.coordinator, runtime.catalog
        ).check_names(0x1111)
        result = await manager.async_init(
            DOMAIN, data={"issue_id": names_issue_id(entry.entry_id, 0x1111)}
        )
        result = await manager.async_configure(
            result["flow_id"], {"next_step_id": "reimport_plc"}
        )
        assert result["type"] == FlowResultType.SHOW_PROGRESS
        await hass.async_block_till_done()
        result = await manager.async_configure(result["flow_id"])
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "done_unchanged")
        assert hass.data[DOMAIN][entry.entry_id] is runtime
        assert entry.data["map"]["program_checksum"] == 0x1111
        assert not _unavailable(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)
