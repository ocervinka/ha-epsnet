"""The editor page's commands: what it is shown, and saving its edits."""

from __future__ import annotations

from pathlib import Path
import re
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.epsnet.config_file import (
    ConfigFileError,
    channels_by_key,
    dump_config,
    load_config,
)
from custom_components.epsnet.editor import (
    EditError,
    edit_config,
    edited_text,
    editor_view,
    text_version,
)
from custom_components.epsnet.file_catalog import first_config
from custom_components.epsnet.pubfile import parse_pub_text
from custom_components.epsnet.runtime_registry import RUNTIME_MODEL_INFOS_BY_CODE
from tests.test_config_file import _house, _set_up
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


def _text() -> str:
    return dump_config(
        first_config(_house().program_layout, parse_pub_text(PROGRAM_VARIABLES), "en")
    )


def _edit(module: str, key: str | None, field: str, value) -> dict:
    return {"module": module, "key": key, "field": field, "value": value}


def test_edits_change_their_keys_and_leave_the_rest_of_the_file():
    text = _text().replace(
        "      in1:\n        name: Input 1\n",
        "      in1:\n        # the reed contact of the back door\n        name: Input 1\n",
    )
    after = edited_text(
        text,
        [
            _edit("sa2-012m-1", None, "name", " Cellar "),
            _edit("sa2-012m-1", "re2", "name", "Pump"),
            _edit("sa2-012m-1", "re2", "as", "light"),
            _edit("sa2-012m-1", "re3", "enabled", False),
            _edit("da2-22m-1", "in1", "as", "door"),
            _edit("da2-22m-1", "in1", "inverted", True),
            _edit("wsb2-40-1", "up1", "events", {"single": "scan", "double": {"counter": "PumpRunHours"}}),
            _edit("sa2-012m-1", "re4", "control", "front_button"),
        ],
    )
    assert "    name: Cellar\n" in after
    assert "      re2:\n        name: Pump\n        ha_type: light\n" in after
    assert "      re3:\n        name: Relay 3\n        enabled: false\n" in after
    assert (
        "      in1:\n        # the reed contact of the back door\n        name: Input 1\n"
        "        device_class: door\n        inverted: true\n" in after
    )
    assert (
        "        events:\n          single: scan\n          double: {counter: PumpRunHours}\n"
        in after
    )
    assert "      re4:\n        name: Relay 4\n        control: front_button\n" in after
    # the counter the button now uses is linked to it
    assert (
        "  linked:\n    - var: PumpRunHours\n      address: R 310\n      type: UINT\n"
        "      channel: wsb2-40-1/up1\n      linked_by: hand\n" in after
    )
    assert "  other:\n" in after and "- var: PumpRunHours" not in after.split("  other:\n")[1]
    # nothing else moved: the same lines, plus the eight new ones and one changed,
    # and the counter's two lines `channel:` and `linked_by:`
    assert len(after.splitlines()) == len(text.splitlines()) + 10

    # and back again: the keys go
    back = edited_text(
        after,
        [
            _edit("sa2-012m-1", "re2", "as", None),
            _edit("da2-22m-1", "in1", "inverted", False),
            _edit("wsb2-40-1", "up1", "events", {}),
            _edit("sa2-012m-1", "re4", "control", None),
        ],
    )
    assert "      re2:\n        name: Pump\n      re3:" in back
    assert "inverted" not in back and "events" not in back and "control" not in back


def test_command_variables_move_between_the_lists():
    after = edited_text(
        _text(), [_edit("sa2-012m-1", "re2", "commands", {"toggle": "PartyMode"})]
    )
    config = load_config(after)
    linked = {v.name: v for v in config.linked}
    assert (linked["PartyMode"].channel, linked["PartyMode"].linked_by) == ("sa2-012m-1/re2", "hand")
    assert "PartyMode" not in {v.name for v in config.other}
    assert "      re2:\n        name: Relay 2\n        commands:\n          toggle: PartyMode\n" in after

    # control: commands is asked for, then the variables are taken away again
    config = edit_config(
        config,
        [
            _edit("sa2-012m-1", "re2", "control", "commands"),
            _edit("sa2-012m-1", "re2", "commands", {}),
        ],
    )
    relay = config.modules[1].channels["re2"]
    assert (relay.control, relay.commands) == (None, {})
    assert not config.linked
    assert [v.name for v in config.other] == ["HeatingSetpoint", "PartyMode", "PumpRunHours"]


def test_an_input_that_is_no_button_any_more_loses_its_events():
    config = edit_config(
        load_config(_text()),
        [
            _edit("da2-22m-1", "in1", "as", "button"),
            _edit("da2-22m-1", "in1", "events", {"single": "scan"}),
        ],
    )
    assert config.modules[2].channels["in1"].events
    config = edit_config(config, [_edit("da2-22m-1", "in1", "as", "motion")])
    assert not config.modules[2].channels["in1"].events


def test_a_relay_can_be_a_socket_and_an_input_a_smoke_detector():
    from custom_components.epsnet.file_catalog import build_file_catalog

    config = edit_config(
        load_config(_text()),
        [
            _edit("sa2-012m-1", "re2", "as", "outlet"),
            _edit("da2-22m-1", "in1", "as", "smoke"),
            _edit("da2-22m-1", "in2", "as", "garage_door"),
        ],
    )
    specs = {spec.key: spec for spec in build_file_catalog(config, _house()).entities}
    assert (specs["sa2-012m-1_re2"].platform, specs["sa2-012m-1_re2"].device_class) == (
        "switch", "outlet",
    )
    assert specs["sa2-012m-1_re3"].device_class is None
    assert (specs["da2-22m-1_in1"].platform, specs["da2-22m-1_in1"].device_class) == (
        "binary_sensor", "smoke",
    )
    assert specs["da2-22m-1_in2"].device_class == "garage_door"


def test_shown_as_is_written_in_the_files_two_keys():
    """The page has one list; the file says the type of entity and its class."""
    from dataclasses import replace

    from custom_components.epsnet.config_file import Rule
    from custom_components.epsnet.editor import shown_word

    config = load_config(_text())

    def keys(config, key: str, word: str | None) -> tuple:
        channel = edit_config(config, [_edit("sa2-012m-1", key, "as", word)]).modules[1].channels[key]
        return channel.ha_type, channel.device_class

    assert config.modules[1].id == "sa2-012m-1"
    # nothing said about it: a switch
    assert keys(config, "re2", "light") == ("light", None)
    assert keys(config, "re2", "outlet") == (None, "outlet")
    assert keys(config, "re2", "switch") == keys(config, "re2", None) == (None, None)
    # a light by the rules (its variable has "lamp" in the name)
    assert shown_word(config, config.modules[1].channels["re1"], "relay") == "light"
    assert keys(config, "re1", "light") == keys(config, "re1", None) == (None, None)
    assert keys(config, "re1", "switch") == ("switch", None)
    assert keys(config, "re1", "outlet") == (None, "outlet")
    # a socket by the rules: a plain switch has to say so in full
    sockets = replace(config, rules=(Rule("*lamp*", {"device_class": "outlet"}),))
    assert keys(sockets, "re1", "outlet") == (None, None)
    assert keys(sockets, "re1", "switch") == (None, "switch")
    assert keys(sockets, "re1", "light") == ("light", None)
    # an input: its class, of all that Home Assistant has for an on/off sensor
    view = editor_view(_text(), _house().program_layout, {}, "en")
    choices = next(c for c in view["modules"][2]["channels"] if c["key"] == "in1")["as_choices"]
    assert choices[:3] == ["button", "battery", "battery_charging"] and "opening" in choices
    assert "contact" not in choices and len(choices) == 29


def test_the_page_has_a_text_for_every_choice_in_each_language():
    from custom_components.epsnet.editor import shown_choices

    script = (Path(__file__).parents[1] / "custom_components/epsnet/frontend/editor.js").read_text("utf-8")
    for word in {"plain", *shown_choices("relay"), *shown_choices("input")}:
        assert len(re.findall(rf"^    as_{word}: \"", script, re.MULTILINE)) == 3, word
    assert "as_contact" not in script


def test_the_page_has_every_text_in_each_language():
    script = (Path(__file__).parents[1] / "custom_components/epsnet/frontend/editor.js").read_text("utf-8")
    texts = script[script.index("const TEXTS = {"):]
    by_language = {}
    for language in ("en", "cs", "sk"):
        start = texts.index(f"\n  {language}: {{")
        by_language[language] = set(re.findall(r"^    (\w+):", texts[start:texts.index("\n  },", start)], re.MULTILINE))
    assert by_language["en"] and by_language["cs"] == by_language["en"] == by_language["sk"]


def test_what_cannot_be_is_refused():
    text = _text()
    with pytest.raises(EditError, match="cannot be empty"):
        edited_text(text, [_edit("sa2-012m-1", "re2", "name", "  ")])
    with pytest.raises(EditError, match="no module"):
        edited_text(text, [_edit("nothing-1", None, "name", "X")])
    with pytest.raises(EditError, match="cannot be changed here"):
        edited_text(text, [_edit("sa2-012m-1", "re2", "var", "X")])
    with pytest.raises(EditError, match="`light` is not something this channel can be"):
        edited_text(text, [_edit("wsb2-40-1", "temperature", "as", "light")])
    with pytest.raises(EditError, match="`contact` is not something"):
        edited_text(text, [_edit("da2-22m-1", "in1", "as", "contact")])
    # the file's own checks, with the line
    with pytest.raises(ConfigFileError, match="`NoSuch` is not in this file's variable lists"):
        edited_text(text, [_edit("sa2-012m-1", "re2", "commands", {"on": "NoSuch"})])


def test_the_page_is_shown_what_each_input_and_output_can_be():
    text = edited_text(_text(), [_edit("sa2-012m-1", "re2", "as", "light")])
    lamp_entity = {"name": "Lamp", "type": "light", "device_class": None, "unit": None, "disabled": False}
    view = editor_view(
        text, _house().program_layout, {"sa2-012m-1_re1": "light.lamp"}, "cs", {"light.lamp": lamp_entity}
    )
    wall, relays, dimmer = view["modules"]
    assert (relays["id"], relays["type"], relays["cib_address"], relays["in_program"]) == (
        "sa2-012m-1", "SA2-012M", "2B3C", True,
    )
    by_key = {channel["key"]: channel for channel in relays["channels"]}
    lamp = by_key["re1"]
    # its variable has "lamp" in the name: a light by the rules
    assert (lamp["as"], lamp["as_default"], lamp["as_choices"]) == (None, "light", ["switch", "light", "outlet"])
    assert (lamp["label"], lamp["var"], lamp["entity_id"]) == (
        "Relé 1", "BalconyLamp", "light.lamp",
    )
    assert by_key["re2"]["as"] == "light" and by_key["re2"]["as_default"] is None
    assert lamp["control_choices"] == ["commands", "direct", "front_button", "never"]
    assert lamp["command_roles"] == ["on", "off", "toggle"]
    assert "as_choices" not in by_key["sw1"] and "control" not in by_key["sw1"]
    button = wall["channels"][0]
    # a wall button is a button and nothing else; it can have events
    assert "as_choices" not in button and button["events"] == {}
    # the variables: each with its list, the entity of the output it sits on and what that is
    # in Home Assistant, and the rules whose pattern takes it
    lamp_variable = next(row for row in view["variables"] if row["name"] == "BalconyLamp")
    assert lamp_variable == {
        "name": "BalconyLamp", "list": "io", "register": "Y", "address": "Y 1.0",
        "type": "BOOL", "access": "read_only", "channel": "sa2-012m-1/re1", "linked_by": None,
        "linked_as": None, "entity_id": "light.lamp", "entity": lamp_entity, "settings": {},
        "rules": [{"match": "*lamp*", "sets": {"ha_type": "light"}}],
    }
    # a linked variable says what it is to its output; it has no entity of its own
    text = edited_text(text, [_edit("sa2-012m-1", "re2", "commands", {"toggle": "PartyMode"})])
    with_command = editor_view(text, _house().program_layout, {}, "cs")
    party = next(row for row in with_command["variables"] if row["name"] == "PartyMode")
    assert (party["list"], party["linked_by"], party["linked_as"]) == ("linked", "hand", {"command": "toggle"})
    assert party["entity_id"] is None and party["entity"] is None and party["rules"] == []
    temperature = next(c for c in wall["channels"] if c["key"] == "temperature")
    assert "events" not in temperature and "inverted" not in temperature
    # what else the rules set for a variable's own entity: each from the last rule that sets
    # it, and only what an entity of that type takes
    rules = (
        "  rules:\n"
        "    - match: '*'\n      scale: 0.1\n      precision: 1\n      min: 5\n      no_value: [-40]\n"
        "      device: Heating\n      fast: true\n      text_encoding: cp1250\n      end_of_day: true\n"
        "    - match: 'Heating*'\n      max: 30\n      scale: 0.5\n"
        "    - match: 'Pump*'\n      choices:\n        0: 'Off'\n        1: Auto\n"
    )
    assert text.count("  rules:\n") == 1
    with_rules = editor_view(text.replace("  rules:\n", rules), _house().program_layout, {}, "cs")
    settings = {row["name"]: row["settings"] for row in with_rules["variables"]}
    assert settings["HeatingSetpoint"] == {
        "scale": 0.5, "precision": 1, "min": 5, "max": 30, "no_value": [-40], "device": "Heating", "fast": True,
    }
    assert settings["PumpRunHours"] == {"choices": {"0": "Off", "1": "Auto"}, "device": "Heating", "fast": True}
    # an input or output has its entity from its module, a linked variable has none
    assert settings["HallTemperature"] == {} and settings["PartyMode"] == {}
    led = next(c for c in wall["channels"] if c["key"] == "green1")
    assert led["control_choices"] == ["commands", "direct", "never"]
    out = next(c for c in dimmer["channels"] if c["key"] == "out1")
    assert out["command_roles"] == ["on", "off", "toggle", "level"] and "as_choices" not in out
    assert next(c for c in dimmer["channels"] if c["key"] == "in1")["inverted"] is False
    assert view["bits"] == ["PartyMode"]
    assert view["numbers"] == ["HallTemperature", "HeatingSetpoint", "PumpRunHours"]


async def test_the_page_loads_plans_and_saves(hass: HomeAssistant, hass_ws_client) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        client = await hass_ws_client(hass)

        async def call(kind: str, **more):
            await client.send_json_auto_id({"type": f"epsnet/editor/{kind}", **more})
            return await client.receive_json()

        entries = (await call("entries"))["result"]
        assert [(e["entry_id"], e["loaded"]) for e in entries] == [(entry.entry_id, True)]
        assert entries[0]["file"].endswith("cpu_127_0_0_1.yaml")

        loaded = (await call("load", entry_id=entry.entry_id, language="en"))["result"]
        assert loaded["unapplied"] is False and "problems" not in loaded
        relay = next(
            c for m in loaded["modules"] if m["id"] == "sa2-012m-1" for c in m["channels"]
            if c["key"] == "re2"
        )
        assert relay["entity_id"] == "switch.sa2_012m_2b3c_relay_2"
        # the overview: the PLC, its entities, and what only the file holds
        plc = loaded["plc"]
        assert plc["title"] == entry.title and plc["host"] == entry.data["host"]
        assert isinstance(plc["connected"], bool)
        counted = loaded["entities"]
        assert counted["enabled"] > 0 and counted["disabled"] >= 0
        assert loaded["rules"] > 0
        assert {"type", "names", "scan_interval", "unsupported"} <= set(plc)
        # the variables of the file, each with its list and, where it has one, its entity
        variables = {row["name"]: row for row in loaded["variables"]}
        assert {row["list"] for row in variables.values()} <= {
            "io", "linked", "other", "custom",
        }

        edits = [
            _edit("sa2-012m-1", "re2", "name", "Pump"),
            _edit("sa2-012m-1", "re3", "as", "light"),
            _edit("sa2-012m-1", "re4", "enabled", False),
        ]
        target = {"entry_id": entry.entry_id, "version": loaded["version"], "edits": edits}
        before = await _config_text(hass, entry)
        plan = (await call("plan", **target))["result"]["plan"]
        assert (plan["changed"], plan["renamed"], plan["replaced"], plan["disabled"]) == (2, 1, 1, 1)
        # a plan writes nothing
        assert await _config_text(hass, entry) == before

        # an edit the file's reader refuses comes back with its line, and nothing is written
        refused = await call(
            "save",
            entry_id=entry.entry_id,
            version=loaded["version"],
            edits=[_edit("sa2-012m-1", "re2", "commands", {"on": "NoSuch"})],
        )
        problem = refused["result"]["problems"][0]
        assert "NoSuch" in problem["message"] and problem["line"] > 0
        assert await _config_text(hass, entry) == before

        saved = await call("save", **target, rename_entity_ids=True)
        assert saved["result"] == {"applied": True}
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "      re2:\n        name: Pump\n" in text
        registry = er.async_get(hass)
        assert hass.states.get("switch.sa2_012m_2b3c_pump") is not None
        assert registry.async_get("light.sa2_012m_2b3c_relay_3") is not None
        assert registry.async_get("switch.sa2_012m_2b3c_relay_3") is None
        assert (
            registry.async_get("switch.sa2_012m_2b3c_relay_4").disabled_by
            is er.RegistryEntryDisabler.INTEGRATION
        )

        # the edits were for the file as it was: for the file of now they are refused
        stale = await call("plan", **target)
        assert stale["error"]["code"] == "file_changed"

        # the same again on the file of now: nothing to change
        again = (await call("load", entry_id=entry.entry_id))["result"]
        assert again["version"] == text_version(text) and again["unapplied"] is False
        nothing = await call(
            "plan", entry_id=entry.entry_id, version=again["version"], edits=edits
        )
        assert nothing["result"] == {"plan": None}
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_file_with_errors_is_shown_with_them(hass: HomeAssistant, hass_ws_client) -> None:
    from pathlib import Path

    from custom_components.epsnet.const import DOMAIN

    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("        name: Relay 2\n", "        nme: Relay 2\n"), encoding="utf-8")
        client = await hass_ws_client(hass)
        await client.send_json_auto_id({"type": "epsnet/editor/load", "entry_id": entry.entry_id})
        loaded = (await client.receive_json())["result"]
        assert loaded["unapplied"] is True and "modules" not in loaded
        assert any("nme" in problem["message"] for problem in loaded["problems"])

        await client.send_json_auto_id({"type": "epsnet/editor/load", "entry_id": "nothing"})
        assert (await client.receive_json())["error"]["code"] == "not_loaded"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_files_text_is_edited_on_the_page(hass: HomeAssistant, hass_ws_client) -> None:
    with _patch_plc_with_a_program_layout():
        entry = await _set_up(hass)
        client = await hass_ws_client(hass)

        async def call(kind: str, **more):
            await client.send_json_auto_id({"type": f"epsnet/editor/{kind}", **more})
            return await client.receive_json()

        loaded = (await call("load", entry_id=entry.entry_id))["result"]
        before = await _config_text(hass, entry)
        assert loaded["text"] == before
        target = {"entry_id": entry.entry_id, "version": loaded["version"]}

        # a text the file's reader refuses comes back with its line, and nothing is written
        broken = before.replace("        name: Relay 2\n", "        nme: Relay 2\n")
        for kind in ("plan", "save"):
            refused = (await call(kind, **target, text=broken))["result"]
            assert refused["problems"][0]["line"] == broken.split("\n").index("        nme: Relay 2") + 1
        assert await _config_text(hass, entry) == before

        # a comment and a name: one entity is renamed, the comment stays in the file
        changed = before.replace(
            "        name: Relay 2\n", "        name: Pump  # the cellar\n"
        ).replace("\n", "\r\n").rstrip()
        plan = (await call("plan", **target, text=changed))["result"]["plan"]
        assert (plan["changed"], plan["renamed"], plan["added"], plan["removed"]) == (1, 1, 0, 0)
        assert await _config_text(hass, entry) == before
        assert (await call("save", **target, text=changed))["result"] == {"applied": True}
        await hass.async_block_till_done()
        text = await _config_text(hass, entry)
        assert "        name: Pump  # the cellar\n" in text and "\r" not in text
        assert hass.states.get("switch.sa2_012m_2b3c_relay_2").name.endswith("Pump")

        # a text written for the file as it was is refused for the file of now
        assert (await call("save", **target, text=before))["error"]["code"] == "file_changed"
        # the edits of fields and a whole text do not go together
        both = await call("plan", **target, text=before, edits=[])
        assert both["error"]["code"] == "invalid_format"

        # a file that cannot be read is still shown as text, and a text that reads well repairs it
        from pathlib import Path

        from custom_components.epsnet.const import DOMAIN

        path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
        path.write_text(text.replace("        name: Pump", "        nme: Pump"), encoding="utf-8")
        bad = (await call("load", entry_id=entry.entry_id))["result"]
        assert bad["problems"] and "nme: Pump" in bad["text"]
        repaired = await call("save", entry_id=entry.entry_id, version=bad["version"], text=text)
        assert repaired["result"] == {"applied": False}
        assert await _config_text(hass, entry) == text
        again = (await call("load", entry_id=entry.entry_id))["result"]
        assert "problems" not in again and again["unapplied"] is False
        await hass.config_entries.async_unload(entry.entry_id)


def _pictures() -> dict[str, str]:
    """The page's drawings of the module types: type -> its shapes."""
    script = Path(__file__).parent.parent / "custom_components/epsnet/frontend/editor.js"
    text = script.read_text(encoding="utf-8")
    start = text.index("const PICTURES = {")
    return dict(
        re.findall(r'^  "([^"]+)": \[\d+, (.*)\],$', text[start : text.index("\n};", start)], re.M)
    )


def test_every_module_type_has_a_picture_whose_parts_are_its_inputs_and_outputs():
    """A part of a picture leads to a row of the page, so it must name one."""
    pictures = _pictures()
    for model in RUNTIME_MODEL_INFOS_BY_CODE.values():
        # the page looks a type up without its variant: SA2-04M/Sn is drawn as SA2-04M
        picture = pictures[model.model.split("/")[0]]
        parts = set(re.findall(r'data-on="([^"]+)"', picture))
        for shared in re.findall(r'data-for="([^"]+)"', picture):
            parts.update(shared.split())
        assert parts <= set(channels_by_key(model)), model.model
        # what has no part of its own is shown on the module's outline
        assert 'class="body"' in picture, model.model
