"""Entities placed from the PLC program's I/O layout (synthetic programs only)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from custom_components.epsnet.file_catalog import build_file_catalog, first_config
from custom_components.epsnet.models import (
    MathFormula,
    PubEntry,
    RuntimeCibGroup,
    RuntimeDiscoveredDevice,
    RuntimeInventory,
)
from custom_components.epsnet.program_layout import (
    BytesProgramSource,
    decode_program_layout,
    layout_fingerprint,
)
from custom_components.epsnet.runtime_registry import lookup_runtime_model_info
from tests.test_program_layout import DEVICE, MASTER, _master, build_program

TABLES_AT = 0x07050000
WSB, RELAY, DIMMER, CIT, CIR = 0x0C36, 0x0C4F, 0x0C1D, 0x0CED, 0x0D20


def _layout(program):
    image, tables = build_program([program])
    layout = decode_program_layout(BytesProgramSource(image, tables))
    return replace(layout, table_address=TABLES_AT)


def _child_record(table_offset: int) -> str:
    record = bytearray(0x66)
    record[0x40:0x44] = (TABLES_AT + table_offset).to_bytes(4, "big")
    return record.hex()


def _inventory(layout, codes, *, pair=True):
    lines = [d for d in layout.masters[0].devices if d.kind == "device"]
    devices = tuple(
        RuntimeDiscoveredDevice(
            key=f"runtime_{index}",
            group_token=0x40015382,
            group_label="CIB I/O BUS",
            group_marker=0x0D,
            group_kind=0x0004,
            runtime_index=index,
            slot_index=index,
            child_token=0x40017000 + index * 0x66,
            runtime_type_code=code,
            model_info=lookup_runtime_model_info(code),
            child_record_hex=_child_record(line.init_offset) if pair else None,
        )
        for index, (code, line) in enumerate(zip(codes, lines))
    )
    group = RuntimeCibGroup(
        token=0x40015382, meta=0x049E, label="CIB I/O BUS", marker=0x0D, kind=4,
        header_hex="", slot_map=tuple(range(len(devices))), devices=devices,
    )
    return RuntimeInventory(
        controller_identity="CPU", root_identity="CPU", root_tokens=(0x400F0000,),
        group_table_token=0x4001093C, groups=(group,), devices=devices,
        program_layout=layout,
    )


HOUSE = _master(
    lines=(
        (MASTER, 3128, 0, 2, 0),
        (DEVICE, 3126, 0x1A2B, 3, 1),  # wall switch: buttons, temperature / LEDs
        (DEVICE, 3151, 0x2B3C, 2, 2),  # relays: local switches / relays
        (DEVICE, 3101, 0x3C4D, 2, 2),  # dimmer: inputs, switches / 2 outputs
    ),
    conv_in=bytes([0x94, 0x01, 0x93, 0x02, 0x01, 0x01]),
    conv_out=bytes([0x01, 0x02, 0xC1, 0xC1]),
)


def _catalog(inventory, entries=()):
    """What the config file first written for this PLC gives."""
    return build_file_catalog(first_config(inventory.program_layout, entries, "en"), inventory)


def _by_key(catalog):
    return {e.key: e for e in catalog.entities if e.from_program}


def test_without_a_map_every_channel_gets_an_entity():
    layout = _layout(HOUSE)
    catalog = _catalog(_inventory(layout, [WSB, RELAY, DIMMER]))
    entities = _by_key(catalog)

    temp = entities["wsb2-40-1_temperature"]
    assert (temp.platform, temp.device_class, temp.enabled_by_default) == ("sensor", "temperature", True)
    entry = catalog.entries_by_name[temp.state_name]
    assert (entry.register, entry.storage, entry.address, entry.data_type) == ("X", "F", 5, "REAL")
    assert temp.transform_read == MathFormula.NONE  # already scaled by the firmware

    up1 = catalog.entries_by_name["wsb2-40-1_up1"]
    assert (up1.register, up1.address, up1.bit) == ("X", 4, 0)
    relay12 = catalog.entries_by_name["sa2-012m-1_re12"]
    assert (relay12.register, relay12.address, relay12.bit) == ("Y", 2, 3)
    out2 = catalog.entries_by_name["da2-22m-1_out2"]
    assert (out2.register, out2.address, out2.data_type) == ("Y", 7, "REAL")
    # nothing is switched by command variables: the relays and LEDs are
    # switches and the dimmer outputs lights that act on the outputs themselves
    assert {e.platform for e in entities.values()} == {
        "sensor", "binary_sensor", "button", "switch", "light"}
    # 4 buttons + temp + 4 LEDs, 12 + 12, 2 + 2 + 2; a press for each of the
    # 4 wall buttons
    assert len(entities) == 9 + 24 + 6 + 4
    devices = {e.device_key for e in entities.values()}
    assert {catalog.devices_by_key[k].name for k in devices} == {
        "WSB2-40 1A2B", "SA2-012M 2B3C", "DA2-22M 3C4D"}


def test_raw_thermometer_is_scaled_in_home_assistant():
    program = _master(lines=((DEVICE, 3126, 1, 3, 1),), conv_in=bytes([0x01, 0x02]), conv_out=b"\x01")
    catalog = _catalog(_inventory(_layout(program), [WSB]))
    temp = _by_key(catalog)["wsb2-40-1_temperature"]
    entry = catalog.entries_by_name[temp.state_name]
    assert (entry.storage, entry.data_type, temp.transform_read) == ("W", "INT", MathFormula.DIV_100)


def test_layout_not_matching_the_module_type_is_reported():
    # a sensor interface whose program has an extra item the descriptor does not know
    program = _master(
        lines=((DEVICE, 3309, 7, 8, 0),),
        conv_in=bytes([0x01, 0x95, 0x95, 0x93, 0x01]),
    )
    catalog = _catalog(_inventory(_layout(program), [CIT]))
    (report,) = catalog.program_report
    assert report["problems"] == ["in: 1 data item(s) more than the module type"]
    assert not _by_key(catalog)


def test_sensor_interface_layout():
    program = _master(lines=((DEVICE, 3309, 7, 7, 0),), conv_in=bytes([0x01, 0x95, 0x95, 0x93]))
    catalog = _catalog(_inventory(_layout(program), [CIT]))
    entities = _by_key(catalog)
    flag = entities["c-it-0200i-1_vld1"]
    assert (flag.diagnostic, flag.enabled_by_default) == (True, False)
    assert catalog.entries_by_name[flag.state_name].bit == 1
    ai2 = catalog.entries_by_name["c-it-0200i-1_ai2"]
    assert (ai2.address, ai2.data_type) == (5, "REAL")
    own = catalog.entries_by_name["c-it-0200i-1_internal_temperature"]
    assert own.address == 9


def test_input_output_module_layout():
    """C-IR-0303M: a word of inputs, a status byte, three analog values / relays."""
    program = _master(
        lines=((DEVICE, 3360, 0x5A6B, 9, 1),),
        conv_in=bytes([0x02, 0x01, 0x93, 0x93, 0x93]),
        conv_out=bytes([0x01]),
    )
    catalog = _catalog(_inventory(_layout(program), [CIR]))
    assert catalog.program_report[0]["problems"] == []
    entities = _by_key(catalog)

    def place(key):
        entry = catalog.entries_by_name[entities[key].state_name]
        return entry.register, entry.address - base[entry.register], entry.bit

    base = {
        "X": catalog.entries_by_name["c-ir-0303m-1_di1"].address,
        "Y": catalog.entries_by_name["c-ir-0303m-1_do1"].address,
    }
    assert place("c-ir-0303m-1_di3") == ("X", 0, 2)
    assert place("c-ir-0303m-1_click1") == ("X", 0, 4)
    assert place("c-ir-0303m-1_press3") == ("X", 1, 2)
    assert place("c-ir-0303m-1_tamper1") == ("X", 1, 4)
    assert place("c-ir-0303m-1_man") == ("X", 2, 6)
    assert place("c-ir-0303m-1_ai1") == ("X", 3, None)
    assert place("c-ir-0303m-1_ai3") == ("X", 11, None)
    assert entities["c-ir-0303m-1_ai2"].device_class == "temperature"
    # no command variables: a relay is a switch that writes its output
    relay = entities["c-ir-0303m-1_do3"]
    assert (relay.platform, relay.direct_output, relay.press_name) == ("switch", True, None)
    assert place("c-ir-0303m-1_do3") == ("Y", 0, 2)
    assert catalog.devices_by_key[relay.device_key].name == "C-IR-0303M 5A6B"


def test_input_output_module_with_parts_switched_off():
    """Only the status byte and one analog input are used in the program."""
    program = _master(lines=((DEVICE, 3360, 0x5A6B, 3, 0),), conv_in=bytes([0x01, 0x93]))
    catalog = _catalog(_inventory(_layout(program), [CIR]))
    assert catalog.program_report[0]["problems"] == []
    keys = {key.removeprefix("c-ir-0303m-1_") for key in _by_key(catalog)}
    assert "ai1" in keys and "vld1" in keys
    assert not any(key.startswith(("di", "do", "click", "press", "ai2")) for key in keys)


def test_input_output_module_with_its_flags_joined_and_analog_inputs_switched_off():
    """One code for the inputs and the status byte, three places of unused values."""
    program = _master(
        lines=((DEVICE, 3360, 0x5A6B, 3, 1),),
        conv_in=bytes([0x03, 0x44, 0x44, 0x44]),
        conv_out=bytes([0x01]),
    )
    catalog = _catalog(_inventory(_layout(program), [CIR]))
    assert catalog.program_report[0]["problems"] == []
    entities = _by_key(catalog)
    base = catalog.entries_by_name["c-ir-0303m-1_di1"].address

    def place(key):
        entry = catalog.entries_by_name[entities[key].state_name]
        return entry.address - base, entry.bit

    assert place("c-ir-0303m-1_press3") == (1, 2)
    assert place("c-ir-0303m-1_tamper3") == (1, 6)
    # the status byte is the third byte of the same code
    assert place("c-ir-0303m-1_ouf1") == (2, 0)
    assert place("c-ir-0303m-1_man") == (2, 6)
    assert not any(key.endswith(("_ai1", "_ai2", "_ai3")) for key in entities)
    assert entities["c-ir-0303m-1_do2"].platform == "switch"


def test_flag_items_joined_into_one_code_keep_their_bytes():
    # a dimmer whose inputs and local switches come as one two-byte code
    program = _master(
        lines=((DEVICE, 3101, 0x3C4D, 2, 2),),
        conv_in=bytes([0x02]),
        conv_out=bytes([0xC1, 0xC1]),
    )
    catalog = _catalog(_inventory(_layout(program), [DIMMER]))
    assert catalog.program_report[0]["problems"] == []
    in2 = catalog.entries_by_name["da2-22m-1_in2"]
    sw2 = catalog.entries_by_name["da2-22m-1_sw2"]
    assert (in2.address, in2.bit) == (0, 1)
    assert (sw2.address, sw2.bit) == (1, 1)


def test_sensor_interface_with_its_own_thermometer_switched_off():
    program = _master(lines=((DEVICE, 3309, 7, 5, 0),), conv_in=bytes([0x01, 0x93, 0x93, 0x44]))
    catalog = _catalog(_inventory(_layout(program), [CIT]))
    assert catalog.program_report[0]["problems"] == []
    keys = {key.removeprefix("c-it-0200i-1_") for key in _by_key(catalog)}
    assert {"ai1", "ai2"} <= keys
    assert "internal_temperature" not in keys


def test_sensor_interface_with_its_own_thermometer_left_out():
    # its own thermometer switched off, by a tool that leaves its place out
    program = _master(lines=((DEVICE, 3309, 7, 5, 0),), conv_in=bytes([0x01, 0x93, 0x93]))
    catalog = _catalog(_inventory(_layout(program), [CIT]))
    assert catalog.program_report[0]["problems"] == []
    keys = {key.removeprefix("c-it-0200i-1_") for key in _by_key(catalog)}
    assert {"ai1", "ai2", "vld1"} <= keys
    assert "internal_temperature" not in keys


def test_wall_switch_with_its_thermometer_left_out():
    program = _master(lines=((DEVICE, 3126, 0x1A2B, 1, 1),), conv_in=b"\x01", conv_out=b"\x01")
    catalog = _catalog(_inventory(_layout(program), [WSB]))
    assert catalog.program_report[0]["problems"] == []
    keys = {key.removeprefix("wsb2-40-1_") for key in _by_key(catalog)}
    assert {"up1", "down2", "red2"} <= keys
    assert "temperature" not in keys


def test_a_part_the_program_does_not_use_waits_in_the_file():
    line = (DEVICE, 3126, 0x1A2B, 1, 1)
    without = _inventory(_layout(_master(lines=(line,), conv_in=b"\x01", conv_out=b"\x01")), [WSB])
    config = first_config(without.program_layout, (), "en")
    (module,) = config.modules
    # the file has the thermometer's line, though this program does not use it
    assert module.channels["temperature"].name == "Temperature"
    catalog = build_file_catalog(config, without)
    assert catalog.program_report[0]["not_used"] == ["temperature"]
    assert catalog.program_report[0]["problems"] == []
    assert "wsb2-40-1_temperature" not in _by_key(catalog)

    # the thermometer is switched on later: the same file gives its entity, as named there
    named = replace(
        config,
        modules=(
            replace(
                module,
                channels={
                    **module.channels,
                    "temperature": replace(module.channels["temperature"], name="Hall"),
                },
            ),
        ),
    )
    with_it = _inventory(
        _layout(
            _master(
                lines=((DEVICE, 3126, 0x1A2B, 3, 1),), conv_in=bytes([0x01, 0x02]), conv_out=b"\x01"
            )
        ),
        [WSB],
    )
    catalog = build_file_catalog(named, with_it)
    assert catalog.program_report[0]["not_used"] == []
    assert _by_key(catalog)["wsb2-40-1_temperature"].name == "Hall"

    # a line deleted from the file stays deleted
    deleted = replace(
        config,
        modules=(
            replace(
                module,
                channels={k: c for k, c in module.channels.items() if k != "temperature"},
            ),
        ),
    )
    assert "wsb2-40-1_temperature" not in _by_key(build_file_catalog(deleted, with_it))


@pytest.mark.parametrize(
    ("hw", "code", "conv_in", "raw_in", "temperature_at"),
    [
        (3101, DIMMER, bytes([0x01, 0x01, 0x93]), 4, 2),  # dimmer: inputs, switches, thermometer
        (3150, 0x0C4E, bytes([0x02, 0x93]), 4, 2),  # input module: inputs and tampers, thermometer
    ],
)
def test_module_with_its_thermometer_switched_on(hw, code, conv_in, raw_in, temperature_at):
    program = _master(
        lines=((DEVICE, hw, 0x0042, raw_in, 2 if hw == 3101 else 0),),
        conv_in=conv_in,
        conv_out=bytes([0xC1, 0xC1]) if hw == 3101 else b"",
    )
    catalog = _catalog(_inventory(_layout(program), [code]))
    assert catalog.program_report[0]["problems"] == []
    entities = _by_key(catalog)
    module = "da2-22m-1" if hw == 3101 else "im2-40b-1"
    temp = entities[f"{module}_temperature"]
    entry = catalog.entries_by_name[temp.state_name]
    first = min(catalog.entries_by_name[e.state_name].address
                for e in entities.values() if catalog.entries_by_name[e.state_name].register == "X")
    assert (entry.address - first, entry.data_type, temp.device_class) == (
        temperature_at, "REAL", "temperature")


def test_input_module_tamper_contacts_follow_the_two_unused_bits():
    """IM2-140M: inputs in bits 0-13, tamper contacts in bits 16-22 of one 3-byte item."""
    program = _master(lines=((DEVICE, 3109, 0x0042, 3, 0),), conv_in=bytes([0x03]))
    catalog = _catalog(_inventory(_layout(program), [0x0C25]))
    assert catalog.program_report[0]["problems"] == []
    in14 = catalog.entries_by_name["im2-140m-1_in14"]
    tamper1 = catalog.entries_by_name["im2-140m-1_tamper1"]
    tamper7 = catalog.entries_by_name["im2-140m-1_tamper7"]
    assert in14.bit == 5  # bit 13 of the item
    assert (tamper1.address - in14.address, tamper1.bit) == (1, 0)
    assert (tamper7.address - in14.address, tamper7.bit) == (1, 6)


def test_fingerprint_ignores_raw_bytes_but_not_the_layout():
    a = _layout(HOUSE)
    assert layout_fingerprint(a) == layout_fingerprint(replace(a, reads={"image": {0: b"x"}}))
    moved = _layout(replace_house_start(HOUSE, 100))
    assert layout_fingerprint(a) != layout_fingerprint(moved)
    assert layout_fingerprint(None) is None


def replace_house_start(program, iin):
    return {**program, "iin": iin}


@pytest.mark.asyncio
async def test_watcher_settles_reloads_or_reports(monkeypatch):
    from types import SimpleNamespace

    from homeassistant.helpers import issue_registry as ir

    from custom_components.epsnet import program_watch

    created, deleted, reloads = [], [], []
    monkeypatch.setattr(ir, "async_create_issue", lambda *a, **k: created.append(a[2]))
    monkeypatch.setattr(ir, "async_delete_issue", lambda *a, **k: deleted.append(a[2]))
    layout = _layout(HOUSE)
    catalog = _catalog(_inventory(layout, [WSB, RELAY, DIMMER]))

    class Client:
        def __init__(self, inventories):
            self.inventories = list(inventories)

        async def get_point_values(self, points):
            return {"s70": 0x1234}

        async def discover_runtime_inventory(self):
            item = self.inventories.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

    class Coordinator:
        program_layout_stale = False

        def async_update_listeners(self):
            pass

        def program_seen(self, checksum):
            pass

    async def no_sleep(_):
        return None

    hass = SimpleNamespace(config_entries=SimpleNamespace(async_schedule_reload=reloads.append))
    entry = SimpleNamespace(entry_id="e1", data={})  # no variable names

    def watcher(inventories):
        coordinator = Coordinator()
        w = program_watch.ProgramWatcher(hass, entry, Client(inventories), coordinator, catalog,
                                         sleep=no_sleep)
        w.baseline = 0x1111
        return w, coordinator

    same = _inventory(layout, [WSB, RELAY, DIMMER])
    w, coordinator = watcher([same])
    await w.handle_change()
    assert (coordinator.program_layout_stale, w.baseline, reloads) == (False, 0x1234, [])

    moved = _inventory(_layout(replace_house_start(HOUSE, 100)), [WSB, RELAY, DIMMER])
    w, coordinator = watcher([program_watch.EpsnetError("busy"), moved])
    await w.handle_change()
    assert reloads == ["e1"]

    broken = replace(same, program_layout=replace(layout, error="not readable"))
    w, coordinator = watcher([broken, broken, broken])
    await w.handle_change()
    assert coordinator.program_layout_stale is True
    assert created == ["program_changed_e1"]
    assert w.baseline == 0x1234  # no new attempt until the checksum changes again


MAP_ADDED_LATER = """SW_hall_UP1 X B 4 .0 BOOL PUB_INOUT
SW_hall_DOWN1 X B 4 .1 BOOL PUB_INOUT
SW_hall_UP2 X B 4 .2 BOOL PUB_INOUT
SW_hall_DOWN2 X B 4 .3 BOOL PUB_INOUT
SW_hall_TERM X F 5 REAL PUB_INOUT
SW_hall_GREEN1 R B 100 .0 BOOL PUB_INOUT
SW_hall_GREEN1_ON R B 101 .0 BOOL PUB_INOUT
SW_hall_GREEN1_OFF R B 101 .1 BOOL PUB_INOUT
"""


CRC = 0x0D31


@pytest.mark.parametrize(
    ("conv_in", "raw_in", "expected"),
    [
        # buttons, thermometer + humidity, external thermometer, then internal data
        (bytes([0x01, 0x95, 0x01, 0x95, 1, 1, 1, 1, 1]), 11,
         {"temperature": ("X", 1, "REAL"), "humidity": ("X", 5, "USINT"),
          "external_temperature": ("X", 6, "REAL")}),
        # external thermometer switched off in the program
        (bytes([0x01, 0x95, 0x01, 1, 1, 1, 1, 1]), 9,
         {"temperature": ("X", 1, "REAL"), "humidity": ("X", 5, "USINT")}),
        # the internal data as one code
        (bytes([0x01, 0x95, 0x01, 0x95, 0x05]), 11,
         {"temperature": ("X", 1, "REAL"), "humidity": ("X", 5, "USINT"),
          "external_temperature": ("X", 6, "REAL")}),
        # an unknown code in the internal data: what comes before it is still placed
        (bytes([0x01, 0x95, 0x01, 0x95, 0xEE]), 11,
         {"temperature": ("X", 1, "REAL"), "humidity": ("X", 5, "USINT"),
          "external_temperature": ("X", 6, "REAL")}),
    ],
)
def test_room_controller_variants(conv_in, raw_in, expected):
    program = _master(
        lines=((DEVICE, 3377, 0x5A5A, raw_in, 24),),
        conv_in=conv_in,
        conv_out=bytes([0x02] * 4 + [0x01] * 16),  # display contents: not described
    )
    catalog = _catalog(_inventory(_layout(program), [CRC]))
    entities = _by_key(catalog)
    values = {k.removeprefix("c-rc-0011r-1_"): catalog.entries_by_name[k] for k, e in entities.items()
              if e.platform == "sensor"}
    assert {k: (v.register, v.address, v.data_type) for k, v in values.items()} == expected
    buttons = [k for k, e in entities.items() if "_button" in k and e.platform == "binary_sensor"]
    assert len(buttons) == 5
    # the buttons are taken from the module's description, not tried: never pressed
    assert not any(e.platform == "button" for e in entities.values())
    assert all(e.platform != "sensor" or e.device_class in ("temperature", "humidity")
               for e in entities.values())
    # the external temperature starts disabled (often nothing is connected), the rest enabled
    assert {k.removeprefix("c-rc-0011r-1_"): entities[k].enabled_by_default
            for k in entities if entities[k].platform == "sensor"} == {
        key: key != "external_temperature" for key in expected}


def test_room_controller_buttons_are_read_as_the_number_of_the_button_held():
    from custom_components.epsnet.models import apply_formula

    program = _master(
        lines=((DEVICE, 3377, 0x5A5A, 11, 24),),
        conv_in=bytes([0x01, 0x95, 0x01, 0x95, 1, 1, 1, 1, 1]),
        conv_out=bytes([0x02] * 4 + [0x01] * 16),
    )
    catalog = _catalog(_inventory(_layout(program), [CRC]))
    buttons = {
        k.removeprefix("c-rc-0011r-1_"): e for k, e in _by_key(catalog).items()
        if "_button" in k and e.platform == "binary_sensor"
    }
    # all five read the module's first input byte
    places = {(catalog.entries_by_name[e.state_name].register,
               catalog.entries_by_name[e.state_name].address,
               catalog.entries_by_name[e.state_name].bit,
               catalog.entries_by_name[e.state_name].data_type) for e in buttons.values()}
    assert places == {("X", 0, None, "USINT")}
    # what a real controller sent while its buttons were pressed one by one, from the left:
    # the button's number, and bit 4 while a button is held
    held = {0x00: None, 0x11: "button1", 0x12: "button2", 0x13: "button3",
            0x14: "button4", 0x15: "button5"}
    for raw, pressed in held.items():
        on = {key for key, e in buttons.items() if apply_formula(raw, e.transform_read)}
        assert on == ({pressed} if pressed else set()), hex(raw)


def test_diagnostics_list_bits_two_map_variables_share():
    from custom_components.epsnet.diagnostics import map_shared_addresses

    blob = {"entries": [
        {"name": "relay_1", "register": "Y", "address": 0, "bit": 0},
        {"name": "relay_9", "register": "Y", "address": 0, "bit": 0},  # belongs on Y1.0
        {"name": "relay_2", "register": "Y", "address": 0, "bit": 1},
        {"name": "whole_byte", "register": "Y", "address": 0, "bit": None},
        {"name": "flag_a", "register": "R", "address": 5, "bit": 0},
        {"name": "flag_b", "register": "R", "address": 5, "bit": 0},
    ]}
    assert map_shared_addresses(blob) == [{"address": "Y0.0", "pub_entries": ["relay_1", "relay_9"]}]
    assert map_shared_addresses(None) == []


@pytest.mark.asyncio
async def test_reimport_of_a_file_naming_no_module_is_refused_with_program_entities(
    hass, tmp_path, enable_custom_integrations
):
    """Program-placed entities exist with any file, so they must not make a
    .pub of another project look like a match."""
    import asyncio
    import contextlib
    from unittest.mock import AsyncMock, patch

    from homeassistant.data_entry_flow import FlowResultType
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.epsnet.const import DOMAIN

    inventory = _inventory(_layout(HOUSE), [WSB, RELAY, DIMMER])
    upload = tmp_path / "other.pub"
    upload.write_text("unrelated_counter R W 100 INT PUB_INOUT\n", encoding="utf-8")

    @contextlib.contextmanager
    def _process(_hass, _file_id):
        yield upload

    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="EPSNET",
        data={"name": "EPSNET", "host": "127.0.0.1", "port": 61682,
              "local_port": 61681, "scan_interval": 500},
    )
    entry.add_to_hass(hass)

    async def _inventory_soon(*_a, **_k):
        await asyncio.sleep(0)  # let the flow show its progress step
        return inventory

    with patch.multiple(
        "custom_components.epsnet.epsnet_udp.EpsnetUdpClient",
        discover_runtime_inventory=AsyncMock(side_effect=_inventory_soon),
        async_fetch_pub_from_plc=AsyncMock(return_value=("SIM PLC", ())),
        get_values=AsyncMock(return_value={}),
        get_point_values=AsyncMock(return_value={}),
        async_close=AsyncMock(),
    ), patch("homeassistant.components.file_upload.process_uploaded_file", _process), \
            patch("custom_components.epsnet.program_watch.ProgramWatcher.run", AsyncMock()):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        old_data = dict(entry.data)

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "reimport_file"})
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"})
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})

    assert result["type"] == FlowResultType.FORM and result["step_id"] == "reimport_file"
    assert result["errors"] == {"map_file": "pub_no_match"}
    assert dict(entry.data) == old_data
    await hass.config_entries.async_unload(entry.entry_id)
