"""Control without command variables: wall buttons are pressed, outputs are
switched through their front buttons or by a value written into them.

Synthetic programs only. Addresses in the test house: wall switch buttons
X4.0-3, LEDs Y0.0-3; relay module front buttons X9.0-X10.3, relays Y1.0-Y2.3;
dimmer front buttons X12.0-1, outputs Y3 and Y7.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.epsnet.file_catalog import build_file_catalog, first_config
from custom_components.epsnet.const import DOMAIN
from tests.test_integration import (
    _CLIENT,
    _change_config,
    _finish_progress,
    _patch_plc_with_a_program_layout,
    _pick_found_plc,
)
from tests.test_program_entities import DIMMER, HOUSE, RELAY, WSB, _inventory, _layout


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


def _catalog():
    inventory = _inventory(_layout(HOUSE), [WSB, RELAY, DIMMER])
    return build_file_catalog(first_config(inventory.program_layout, (), "en"), inventory)


class _Plc:
    """Inputs and outputs as a PLC keeps them.

    ``front_buttons``: the program flips relay n on a press of front button n
    (a dimmer output goes to 100 or 0). ``assigns_outputs``: the program
    assigns its outputs every cycle, so a value written into one does not stay.
    """

    def __init__(self, *, front_buttons=True, assigns_outputs=False):
        self.values: dict[tuple[str, int, int | None], object] = {}
        self.front_buttons = front_buttons
        self.assigns_outputs = assigns_outputs
        self.written: list[tuple[tuple[str, int, int | None], object]] = []

    async def get_values(self, entries, *_a, **_k):
        return {e.name: self.values.get((e.register, e.address, e.bit), 0) for e in entries}

    async def set_value(self, entry, value):
        place = (entry.register, entry.address, entry.bit)
        self.written.append((place, value))
        if entry.register == "Y":
            if not self.assigns_outputs:
                self.values[place] = value
        elif self.front_buttons and entry.address in (9, 10):
            # relay module: front button n (X9.0..) flips relay n (Y1.0..)
            output = ("Y", entry.address - 8, entry.bit)
            self.values[output] = 0 if self.values.get(output) else 1
        elif self.front_buttons and entry.address == 12:
            # dimmer: front button 1 / 2 (X12.0 / .1) takes output Y3 / Y7 to 100 or 0
            output = ("Y", 3 + 4 * entry.bit, None)
            self.values[output] = 0.0 if self.values.get(output) else 100.0


async def _set_up_without_a_map(hass: HomeAssistant, plc: _Plc):
    result = await _finish_progress(hass, await _pick_found_plc(hass))
    assert result["step_id"] == "no_map"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "inventory_only"}
    )
    await hass.async_block_till_done()
    return result["result"]


def _patch_plc(plc: _Plc):
    return patch.multiple(
        _CLIENT,
        get_values=AsyncMock(side_effect=plc.get_values),
        set_value=AsyncMock(side_effect=plc.set_value),
    )


@pytest.fixture
def _fast_confirm():
    with patch("custom_components.epsnet.coordinator.PRESS_CONFIRM_SECONDS", 0.05), patch(
        "custom_components.epsnet.coordinator.PRESS_POLL_SECONDS", 0.001
    ), patch("custom_components.epsnet.coordinator.OUTPUT_CONFIRM_SECONDS", 0.001):
        yield


async def test_an_output_is_written_and_read_back(hass: HomeAssistant, _fast_confirm) -> None:
    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        relay = "switch.sa2_012m_2b3c_relay_5"
        assert hass.states.get(relay).state == "off"

        await hass.services.async_call("switch", "turn_on", {"entity_id": relay}, blocking=True)
        assert plc.written == [(("Y", 1, 4), True)]
        assert hass.states.get(relay).state == "on"

        # already on: nothing is written
        await hass.services.async_call("switch", "turn_on", {"entity_id": relay}, blocking=True)
        assert len(plc.written) == 1

        await hass.services.async_call("switch", "turn_off", {"entity_id": relay}, blocking=True)
        assert plc.written[1:] == [(("Y", 1, 4), False)]
        assert hass.states.get(relay).state == "off"

        # a wall button is simply pressed
        await hass.services.async_call(
            "button", "press", {"entity_id": "button.wsb2_40_1a2b_button_2_up_press"}, blocking=True
        )
        assert plc.written[2:] == [(("X", 4, 2), True)]
        await hass.config_entries.async_unload(entry.entry_id)


_RELAY_5 = "      re5:\n        name: Relay 5\n"


async def test_front_button_control_presses_only_when_needed(
    hass: HomeAssistant, _fast_confirm
) -> None:
    """``control: front_button`` in the config file: the output is switched by
    a press of its button on the module, and written when that changes nothing."""
    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        await _change_config(hass, entry, _RELAY_5, _RELAY_5 + "        control: front_button\n")
        relay = "switch.sa2_012m_2b3c_relay_5"

        await hass.services.async_call("switch", "turn_on", {"entity_id": relay}, blocking=True)
        assert plc.written == [(("X", 9, 4), True)]
        assert hass.states.get(relay).state == "on"

        # already on: no press (a press would switch it off)
        await hass.services.async_call("switch", "turn_on", {"entity_id": relay}, blocking=True)
        assert len(plc.written) == 1

        # the program has no rule for the button: the press first, then the output itself
        plc.front_buttons = False
        await hass.services.async_call("switch", "turn_off", {"entity_id": relay}, blocking=True)
        assert plc.written[1:] == [(("X", 9, 4), True), (("Y", 1, 4), False)]
        assert hass.states.get(relay).state == "off"

        # another relay of the module is still written directly
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": "switch.sa2_012m_2b3c_relay_6"}, blocking=True
        )
        assert plc.written[3:] == [(("Y", 1, 5), True)]
        await hass.config_entries.async_unload(entry.entry_id)


async def test_control_never_only_shows_the_output(hass: HomeAssistant, _fast_confirm) -> None:
    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        await _change_config(hass, entry, _RELAY_5, _RELAY_5 + "        control: never\n")
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                "switch", "turn_on", {"entity_id": "switch.sa2_012m_2b3c_relay_5"}, blocking=True
            )
        assert plc.written == []
        await hass.config_entries.async_unload(entry.entry_id)


async def test_switch_reports_a_program_that_controls_the_output_itself(
    hass: HomeAssistant, _fast_confirm, caplog
) -> None:
    plc = _Plc(front_buttons=False, assigns_outputs=True)
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        relay = "switch.sa2_012m_2b3c_relay_5"
        with pytest.raises(HomeAssistantError) as raised:
            await hass.services.async_call("switch", "turn_on", {"entity_id": relay}, blocking=True)
        assert raised.value.translation_key == "output_write_did_not_stay"
        assert raised.value.translation_placeholders == {"name": "SA2-012M 2B3C Relay 5"}
        assert plc.written == [(("Y", 1, 4), True)]
        assert hass.states.get(relay).state == "off"
        # the failure is also in the log, where one made from the UI can be found later
        assert (
            "SA2-012M 2B3C Relay 5 is not as wanted after a value written into it: "
            "the PLC program controls this output itself"
        ) in caplog.text
        await hass.config_entries.async_unload(entry.entry_id)


async def test_an_led_is_a_switch_that_writes_its_output(
    hass: HomeAssistant, _fast_confirm
) -> None:
    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        led = "switch.wsb2_40_1a2b_red_led_1"
        assert hass.states.get(led).state == "off"
        await hass.services.async_call("switch", "turn_on", {"entity_id": led}, blocking=True)
        (place, value), = plc.written
        assert place[0] == "Y" and value is True
        assert hass.states.get(led).state == "on"

        # a program that drives its LEDs takes the value back: the switch says so
        plc.assigns_outputs = True
        with pytest.raises(HomeAssistantError) as raised:
            await hass.services.async_call("switch", "turn_off", {"entity_id": led}, blocking=True)
        assert raised.value.translation_key == "output_write_did_not_stay"
        assert raised.value.translation_placeholders == {"name": "WSB2-40 1A2B Red LED 1"}
        assert hass.states.get(led).state == "on"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_dimmer_output_is_a_light_with_a_written_level(
    hass: HomeAssistant, _fast_confirm
) -> None:
    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        light = "light.da2_22m_3c4d_output_2"
        assert hass.states.get(light).state == "off"

        await hass.services.async_call("light", "turn_on", {"entity_id": light}, blocking=True)
        assert plc.written == [(("Y", 7, None), 100.0)]
        assert hass.states.get(light).attributes["brightness"] == 255

        await hass.services.async_call(
            "light", "turn_on", {"entity_id": light, "brightness": 102}, blocking=True
        )
        assert plc.written[1:] == [(("Y", 7, None), 40.0)]
        assert hass.states.get(light).attributes["brightness"] == 102

        await hass.services.async_call("light", "turn_off", {"entity_id": light}, blocking=True)
        assert plc.written[2:] == [(("Y", 7, None), 0.0)]
        assert hass.states.get(light).state == "off"

        # with the front button chosen, on is a press of it
        output = "      out2:\n        name: Output 2\n"
        await _change_config(hass, entry, output, output + "        control: front_button\n")
        await hass.services.async_call("light", "turn_on", {"entity_id": light}, blocking=True)
        assert plc.written[3:] == [(("X", 12, 1), True)]
        assert hass.states.get(light).state == "on"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_relay_shown_as_a_light_is_written_as_a_relay(
    hass: HomeAssistant, _fast_confirm
) -> None:
    from homeassistant.helpers import entity_registry as er

    plc = _Plc()
    with _patch_plc_with_a_program_layout(), _patch_plc(plc):
        entry = await _set_up_without_a_map(hass, plc)
        await _change_config(hass, entry, _RELAY_5, _RELAY_5 + "        ha_type: light\n")
        registry = er.async_get(hass)
        # another kind of entity: the switch is gone, the light is new
        assert registry.async_get("switch.sa2_012m_2b3c_relay_5") is None
        light = "light.sa2_012m_2b3c_relay_5"
        await hass.services.async_call("light", "turn_on", {"entity_id": light}, blocking=True)
        assert plc.written == [(("Y", 1, 4), True)]
        assert hass.states.get(light).state == "on"
        assert "brightness" not in hass.states.get(light).attributes["supported_color_modes"]
        await hass.config_entries.async_unload(entry.entry_id)


async def test_the_sensor_an_output_had_before_gives_way_to_its_switch(hass: HomeAssistant) -> None:
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.epsnet import _async_remove_replaced_entities

    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    catalog = _catalog()

    def add(domain, key):
        return registry.async_get_or_create(
            domain, DOMAIN, f"{entry.entry_id}_{key}", config_entry=entry).entity_id

    old_sensor = add("binary_sensor", "sa2-012m-1_re5")
    front_button = add("binary_sensor", "sa2-012m-1_sw5")
    level = add("sensor", "da2-22m-1_out1")
    not_in_catalog = add("sensor", "average_read_duration")

    _async_remove_replaced_entities(hass, entry, catalog)
    assert registry.async_get(old_sensor) is None
    # the dimmer's level sensor gives way to its light
    assert registry.async_get(level) is None
    for kept in (front_button, not_in_catalog):
        assert registry.async_get(kept) is not None
