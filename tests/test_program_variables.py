"""The program's variables that no module entity uses (synthetic programs only).

A program may publish more than the modules' inputs and outputs and the command
variables of lights and switches. Each such variable is offered as an entity of
its own value on the PLC's device, created disabled. Addresses of the test
house: see test_address_pairing.
"""

from __future__ import annotations

from custom_components.epsnet.catalog import PROGRAM_VARIABLES_DEVICE_KEY, build_catalog
from custom_components.epsnet.pubfile import parse_pub_text
from tests.test_program_entities import DIMMER, HOUSE, RELAY, WSB, _inventory, _layout

HALL_LAMP = """
state_OUTPUT_hall_lamp Y B 1 .0 BOOL PUB_OUT
OUTPUT_hall_lamp R B 100 .0 BOOL PUB_INOUT
OUTPUT_hall_lamp_ON R B 100 .1 BOOL PUB_INOUT
OUTPUT_hall_lamp_OFF R B 100 .2 BOOL PUB_INOUT
OUTPUT_hall_lamp_TRIG R B 100 .3 BOOL PUB_INOUT
"""


def _catalog(pub: str, **kwargs):
    inventory = _inventory(_layout(HOUSE), [WSB, RELAY, DIMMER])
    return build_catalog(parse_pub_text(pub), inventory, **kwargs)


def _variables(catalog):
    return {entity.name: entity for entity in catalog.entities if entity.variable}


def test_variables_no_entity_uses_wait_as_disabled_entities_on_the_plc():
    catalog = _catalog(
        HALL_LAMP
        + """
PartyMode R B 300 .2 BOOL PUB_INOUT
HeatingSetpoint R F 200 REAL PUB_INOUT
PumpRunHours R W 310 UINT PUB_INOUT
GarageGateRequest R B 320 .0 BOOL PUB_IN
"""
    )
    variables = _variables(catalog)

    assert {name: spec.platform for name, spec in variables.items()} == {
        "PartyMode": "switch",
        "HeatingSetpoint": "number",
        "PumpRunHours": "number",
        # declared as an input of the program: written, and read all the same
        "GarageGateRequest": "switch",
    }
    for name, spec in variables.items():
        assert spec.key == f"var:{name}"
        assert (spec.state_name, spec.set_value_name) == (name, name)
        assert spec.enabled_by_default is False
        assert spec.device_key == PROGRAM_VARIABLES_DEVICE_KEY
    # the device is the PLC itself, called as it identifies itself
    plc = catalog.devices_by_key[PROGRAM_VARIABLES_DEVICE_KEY]
    assert plc.name == catalog.runtime_inventory.controller_identity.split(" ")[0]
    assert set(plc.entity_keys) == {spec.key for spec in variables.values()}
    assert catalog.variable_entity_count == 4
    # the lamp is switched as before
    lamp = next(e for e in catalog.entities if e.platform == "switch" and not e.variable)
    assert (lamp.state_name, lamp.on_command_name) == ("OUTPUT_hall_lamp", "OUTPUT_hall_lamp_ON")


def test_what_an_entity_already_stands_for_is_not_offered_again():
    catalog = _catalog(
        HALL_LAMP
        + """
KitchenDoorButton X B 4 .0 BOOL PUB_OUT
BalconyLamp Y B 1 .1 BOOL PUB_OUT
"""
    )
    # neither the lamp's state and commands (also the one it does not use),
    # nor a module's input or output
    assert _variables(catalog) == {}
    assert PROGRAM_VARIABLES_DEVICE_KEY not in catalog.devices_by_key


def test_a_variable_outside_the_programs_memory_is_only_shown():
    catalog = _catalog(
        """
BoilerRuns R B 320 .0 BOOL PUB_OUT
OutdoorTemperature R F 330 REAL PUB_OUT
SystemTick S B 20 .0 BOOL PUB_INOUT
SpareInput X B 900 .0 BOOL PUB_INOUT
SpareAnalog X F 904 REAL PUB_INOUT
"""
    )
    variables = _variables(catalog)
    assert {name: (spec.platform, spec.set_value_name) for name, spec in variables.items()} == {
        # the program publishes them for reading only
        "BoilerRuns": ("binary_sensor", None),
        "OutdoorTemperature": ("sensor", None),
        # system registers and inputs that are no module's are not the program's to set
        "SystemTick": ("binary_sensor", None),
        "SpareInput": ("binary_sensor", None),
        "SpareAnalog": ("sensor", None),
    }
    assert all(not spec.enabled_by_default for spec in variables.values())


def test_far_addresses_and_texts_too_long_for_one_read_are_left_out():
    catalog = _catalog(
        """
LongText R B 500 STRING[255] PUB_OUT
FarFlag R B 70000 .0 BOOL PUB_INOUT
LastWord R W 65535 UINT PUB_INOUT
LastByte R B 65535 USINT PUB_INOUT
"""
    )
    assert set(_variables(catalog)) == {"LastByte"}


def test_time_date_and_text_variables():
    catalog = _catalog(
        """
StairsDelay R L 400 TIME PUB_INOUT
PumpRunTime R L 404 TIME PUB_OUT
WakeUp R L 408 TOD PUB_INOUT
FilterChanged R D 416 DATE PUB_INOUT
LastAlarm R D 424 DT PUB_INOUT
BootTime R D 432 DT PUB_OUT
LastAlarmText R B 500 STRING[20] PUB_INOUT
"""
    )
    shown = {
        spec.key: (spec.name, spec.platform, spec.set_value_name, spec.variable_kind)
        for spec in catalog.entities
        if spec.variable
    }
    assert shown == {
        # nothing tells a duration from a time of day: one entity of each
        "var:StairsDelay#duration": ("StairsDelay (duration)", "number", "StairsDelay", "duration"),
        "var:StairsDelay#time": ("StairsDelay (time of day)", "time", "StairsDelay", "time_of_day"),
        "var:PumpRunTime#duration": ("PumpRunTime (duration)", "sensor", None, "duration"),
        "var:PumpRunTime#time": ("PumpRunTime (time of day)", "sensor", None, "time_of_day"),
        "var:WakeUp": ("WakeUp", "time", "WakeUp", "time_of_day"),
        "var:FilterChanged": ("FilterChanged", "date", "FilterChanged", "date"),
        "var:LastAlarm": ("LastAlarm", "datetime", "LastAlarm", "date_time"),
        "var:BootTime": ("BootTime", "sensor", None, "date_time"),
        # a text is only shown
        "var:LastAlarmText": ("LastAlarmText", "sensor", None, "text"),
    }
    assert all(
        not spec.enabled_by_default and spec.device_key == PROGRAM_VARIABLES_DEVICE_KEY
        for spec in catalog.entities
        if spec.variable
    )
    # both entities of a TIME variable read the one variable
    assert {s.state_name for s in catalog.entities if s.key.startswith("var:StairsDelay")} == {
        "StairsDelay"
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


def test_variables_keep_their_entities_when_the_modules_are_the_programs():
    """An entry set up without a map and given one later: the same variables."""
    pub = HALL_LAMP + "HeatingSetpoint R F 200 REAL PUB_INOUT\n"
    assert _variables(_catalog(pub, program_first=True)).keys() == _variables(_catalog(pub)).keys()
