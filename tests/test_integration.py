"""In-process Home Assistant integration tests (pytest-homeassistant-custom-component).

The EPSNET client is patched with a small synthetic dataset (no PLC, no sockets,
no home data — reuses the catalog test fixtures), so the *real* config flow, entry
setup, platforms, coordinator, and service calls run inside a real in-process
HomeAssistant. This is the HA-idiomatic "tier 3": device I/O is mocked, everything
above it is exercised for real.
"""
from __future__ import annotations

import asyncio
import contextlib
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.epsnet.const import DOMAIN
from custom_components.epsnet.epsnet_udp import DiscoveredPlc
from custom_components.epsnet.pubfile import parse_pub_text

from tests.synthetic import EXACT_MODEL_FIXTURE, EXACT_RUNTIME_INVENTORY

SYNTH_ENTRIES = parse_pub_text(EXACT_MODEL_FIXTURE)
SYNTH_INVENTORY = EXACT_RUNTIME_INVENTORY
_CLIENT = "custom_components.epsnet.epsnet_udp.EpsnetUdpClient"


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations):
    yield


def _patch_client(set_value: AsyncMock):
    """Patch the client so setup runs against synthetic data, not a socket.

    The setup calls yield (``asyncio.sleep(0)``) so the config-flow progress task
    behaves like the real (slow) fetch instead of completing eagerly and skipping
    the progress step.
    """

    async def _inventory(*_a, **_k):
        await asyncio.sleep(0)
        return SYNTH_INVENTORY

    async def _fetch(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", SYNTH_ENTRIES)

    async def _get_values(entries, *_a, **_k):
        # Return a value for every polled entry so entities are *available*
        # (HA skips turn_on on unavailable entities).
        return {e.name: 0 for e in entries}

    return patch.multiple(
        _CLIENT,
        discover_runtime_inventory=AsyncMock(side_effect=_inventory),
        async_fetch_pub_from_plc=AsyncMock(side_effect=_fetch),
        get_values=AsyncMock(side_effect=_get_values),
        set_value=set_value,
        async_close=AsyncMock(),
    )


_SEARCH = "custom_components.epsnet.config_flow.async_search_plcs"
SIM_PLC = DiscoveredPlc("127.0.0.1", "CP9999 B1.0")


@pytest.fixture(autouse=True)
def _no_plc_on_the_network():
    """The network search finds nothing unless a test says otherwise."""
    with patch(_SEARCH, AsyncMock(return_value=[])) as search:
        yield search


@pytest.fixture(autouse=True)
def _no_program_checksum_read():
    """The program watcher and the diagnostics read the PLC's program checksum
    on their own; these tests have no PLC to answer."""
    with patch(
        "custom_components.epsnet.program_watch.read_program_checksum",
        AsyncMock(return_value=None),
    ):
        yield


async def _pick_found_plc(hass: HomeAssistant, found=(SIM_PLC,)) -> dict:
    """Start the flow with ``found`` on the network and pick the first PLC."""
    with patch(_SEARCH, AsyncMock(return_value=list(found))):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
    assert result["type"] == FlowResultType.FORM and result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"plc": found[0].host}
    )


async def _finish_progress(hass: HomeAssistant, result: dict) -> dict:
    """Let the setup task end, then advance as the frontend does."""
    assert result["type"] == FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    return await hass.config_entries.flow.async_configure(result["flow_id"])


async def _run_discover_flow(hass: HomeAssistant) -> dict:
    """The usual path: one PLC found, picked, read -- and the entry exists."""
    result = await _finish_progress(hass, await _pick_found_plc(hass))
    assert result["type"] == FlowResultType.CREATE_ENTRY
    return result


async def test_discover_flow_sets_up_entry_and_entities(hass: HomeAssistant) -> None:
    with _patch_client(AsyncMock()):
        result = await _run_discover_flow(hass)
        await hass.async_block_till_done()

        entry = result["result"]
        assert entry.state is ConfigEntryState.LOADED
        # frozen map persisted (no runtime re-fetch relies on this)
        assert entry.data["map"]["source"] == "plc"
        assert entry.data["map"]["entries"]
        # nothing was asked: the name, ports and intervals are defaults
        assert entry.title == result["title"] == "CP201MK (127.0.0.1)"
        assert (entry.data["port"], entry.data["local_port"]) == (61682, 61681)
        assert (entry.data["scan_interval"], entry.data["fast_scan_interval"]) == (500, 100)
        # without the program's layout no variable can be tied to a module
        assert result["description"] == "read_only_spare"
        assert result["description_placeholders"]["variables"] == str(len(SYNTH_ENTRIES))

        # this PLC's program layout is not read, so its modules are not known:
        # the variables are offered, each as a disabled entity
        from homeassistant.helpers import entity_registry as er

        variables = [
            item
            for item in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
            if item.unique_id.startswith(f"{entry.entry_id}_var:")
        ]
        assert variables and all(item.disabled_by is not None for item in variables)


async def test_turn_on_reaches_the_client_write(hass: HomeAssistant) -> None:
    set_value = AsyncMock()
    with _patch_plc_with_a_program_layout(), patch(f"{_CLIENT}.set_value", set_value):
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "inventory_only"}
        )
        await hass.async_block_till_done()
        # the simulated output never changes, so the call ends in an error;
        # this is about the Home Assistant service reaching the client
        with contextlib.suppress(Exception):
            await hass.services.async_call(
                "switch", "turn_on", {"entity_id": "switch.sa2_012m_2b3c_relay_1"}, blocking=True
            )
        assert set_value.await_count >= 1, "turn_on should reach the client write path"


def _patch_slow_plc(scanned: asyncio.Event, read: asyncio.Event):
    """A PLC whose module scan and names read end when the test says so."""

    async def _inventory(*_a, **_k):
        await scanned.wait()
        return SYNTH_INVENTORY

    async def _fetch(*_a, **_k):
        await read.wait()
        return ("SIM PLC", SYNTH_ENTRIES)

    return patch.multiple(
        _CLIENT,
        discover_runtime_inventory=AsyncMock(side_effect=_inventory),
        async_fetch_pub_from_plc=AsyncMock(side_effect=_fetch),
    )


_FLOW = "custom_components.epsnet.config_flow"


async def test_fetching_the_progress_screen_causes_no_further_fetch(
    hass: HomeAssistant,
) -> None:
    """Home Assistant tells the frontend to fetch the step again whenever a
    fetch returned another text than the one before. Only the flow's own
    refresher may change the text, or every fetch during a read causes the next."""
    scanned, read = asyncio.Event(), asyncio.Event()
    told_to_fetch = []
    hass.bus.async_listen("data_entry_flow_progressed", told_to_fetch.append)
    with _patch_client(AsyncMock()), _patch_slow_plc(scanned, read), patch(
        f"{_FLOW}._PROGRESS_POLL_SECONDS", 60
    ):
        result = await _pick_found_plc(hass)
        assert result["progress_action"] == "connect"
        scanned.set()  # the modules are known: the text to show is another now
        await asyncio.sleep(0.05)

        for _ in range(3):  # the frontend fetches, for whatever reason
            result = await hass.config_entries.flow.async_configure(result["flow_id"])
            assert result["progress_action"] == "connect"
        await asyncio.sleep(0.05)
        assert told_to_fetch == []

        read.set()
        await hass.async_block_till_done()
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()


async def test_the_read_does_not_end_while_the_frontend_is_fetching_new_text(
    hass: HomeAssistant,
) -> None:
    """Any fetch of a finished flow moves it on: the first creates the entry,
    a second finds no flow ("Invalid flow specified"). So a fetch the
    refresher caused must have arrived before the read may end."""
    scanned, read = asyncio.Event(), asyncio.Event()
    told_to_fetch = []
    hass.bus.async_listen("data_entry_flow_progressed", told_to_fetch.append)
    with _patch_client(AsyncMock()), _patch_slow_plc(scanned, read), patch(
        f"{_FLOW}._PROGRESS_POLL_SECONDS", 0.01
    ), patch(f"{_FLOW}._PROGRESS_SETTLE_SECONDS", 30):
        result = await _pick_found_plc(hass)
        scanned.set()
        await asyncio.sleep(0.1)  # the refresher shows the next text...
        assert len(told_to_fetch) == 1  # ...and the frontend is told to fetch it
        read.set()  # the read is over before that fetch arrives
        await asyncio.sleep(0.1)

        # the fetch still finds the read's screen, not the finished flow
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
        assert result["type"] == FlowResultType.SHOW_PROGRESS
        assert result["progress_action"] == "read_names"

        # now the read ends, and the one fetch that follows creates the entry
        await hass.async_block_till_done()
        assert len(told_to_fetch) == 2
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()


async def test_a_read_nobody_watches_ends_after_a_moment(hass: HomeAssistant) -> None:
    """Without a frontend (a script driving the flow) nothing fetches the text."""
    scanned, read = asyncio.Event(), asyncio.Event()
    with _patch_client(AsyncMock()), _patch_slow_plc(scanned, read), patch(
        f"{_FLOW}._PROGRESS_POLL_SECONDS", 0.01
    ), patch(f"{_FLOW}._PROGRESS_SETTLE_SECONDS", 0.2):
        result = await _pick_found_plc(hass)
        scanned.set()
        await asyncio.sleep(0.1)
        read.set()
        await hass.async_block_till_done()
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()


async def test_poll_metric_sensors_take_their_names_from_translations(
    hass: HomeAssistant,
) -> None:
    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()

        names = {
            s.attributes.get("friendly_name") for s in hass.states.async_all("sensor")
        }
        assert any(n and n.endswith("Average read duration") for n in names), names
        assert any(n and n.endswith("Read block count") for n in names), names


async def test_no_plc_found_asks_for_the_address_with_ports_folded_away(
    hass: HomeAssistant,
) -> None:
    with _patch_client(AsyncMock()):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert result["type"] == FlowResultType.FORM and result["step_id"] == "manual"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {"host": " 192.0.2.7 ", "advanced": {"port": 61700, "local_port": 0}},
        )
        result = await _finish_progress(hass, result)
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    data = result["result"].data
    assert (data["host"], data["port"], data["local_port"]) == ("192.0.2.7", 61700, 0)


async def test_unreachable_plc_returns_to_the_address_form_with_an_error(
    hass: HomeAssistant,
) -> None:
    from custom_components.epsnet.epsnet_udp import EpsnetError

    with _patch_client(AsyncMock()), patch(
        f"{_CLIENT}.discover_runtime_inventory", AsyncMock(side_effect=EpsnetError("x"))
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "192.0.2.7", "advanced": {"port": 61682, "local_port": 61681}}
        )
        result = await _finish_progress(hass, result)

    assert result["type"] == FlowResultType.FORM and result["step_id"] == "manual"
    assert result["errors"] == {"host": "cannot_connect"}
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_plcs_already_set_up_are_not_offered_again(hass: HomeAssistant) -> None:
    other = DiscoveredPlc("192.0.2.9", "CP8888 B2.0")
    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()

        with patch(_SEARCH, AsyncMock(return_value=[SIM_PLC, other])):
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "user"}
            )
        options = result["data_schema"].schema["plc"].config["options"]
        assert [o["value"] for o in options] == ["192.0.2.9", "manual"]
        assert options[0]["label"] == "CP8888 B2.0 · 192.0.2.9"

        # "Enter an address myself" leads to the address form.
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"plc": "manual"}
        )
        assert result["type"] == FlowResultType.FORM and result["step_id"] == "manual"
        # ... where an address that is already set up is refused.
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "127.0.0.1", "advanced": {"port": 61682, "local_port": 61681}}
        )
        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "already_configured"


async def test_plc_in_use_offers_to_try_again(hass: HomeAssistant) -> None:
    from custom_components.epsnet.epsnet_udp import PlcBusyError

    async def _busy(*_a, **_k):
        await asyncio.sleep(0)
        raise PlcBusyError("held")

    with _patch_client(AsyncMock()):
        with patch(f"{_CLIENT}.async_fetch_pub_from_plc", AsyncMock(side_effect=_busy)):
            result = await _finish_progress(hass, await _pick_found_plc(hass))
            assert result["type"] == FlowResultType.MENU and result["step_id"] == "busy"
            assert result["menu_options"] == ["retry", "upload"]

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "retry"}
        )
        result = await _finish_progress(hass, result)
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()


async def test_a_plc_noticed_on_the_network_is_offered_and_added(
    hass: HomeAssistant,
) -> None:
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

    info = DhcpServiceInfo(ip="127.0.0.1", hostname="", macaddress="000a14010203")
    with _patch_client(AsyncMock()), patch(_SEARCH, AsyncMock(return_value=[SIM_PLC])) as search:
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "dhcp"}, data=info
        )
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "discovery_confirm"
        assert result["description_placeholders"] == {"ident": "CP9999 B1.0", "host": "127.0.0.1"}
        search.assert_awaited_once_with(["127.0.0.1"])  # asked that address only

        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        result = await _finish_progress(hass, result)
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert result["result"].unique_id == "00:0a:14:01:02:03"

        # Seen again, also at a new address: no second card, the address follows.
        moved = DhcpServiceInfo(ip="192.0.2.44", hostname="", macaddress="000a14010203")
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "dhcp"}, data=moved
        )
        await hass.async_block_till_done()
        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "already_configured"
        assert hass.config_entries.async_entries(DOMAIN)[0].data["host"] == "192.0.2.44"


async def test_a_network_card_that_is_no_plc_is_not_offered(hass: HomeAssistant) -> None:
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

    info = DhcpServiceInfo(ip="192.0.2.50", hostname="", macaddress="000a14aabbcc")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "dhcp"}, data=info
    )
    assert result["type"] == FlowResultType.ABORT and result["reason"] == "no_plc"


async def test_a_plc_set_up_by_host_name_is_not_offered_again(hass: HomeAssistant) -> None:
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="PLC",
        data={"host": "plc.example", "port": 61682, "local_port": 61681, "scan_interval": 500},
    ).add_to_hass(hass)
    info = DhcpServiceInfo(ip="192.0.2.60", hostname="", macaddress="000a14010203")
    with patch("socket.gethostbyname", return_value="192.0.2.60"), patch(
        _SEARCH, AsyncMock(return_value=[DiscoveredPlc("192.0.2.60", "CP9999 B1.0")])
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "dhcp"}, data=info
        )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_adding_by_hand_settles_the_discovered_card(hass: HomeAssistant) -> None:
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

    info = DhcpServiceInfo(ip="127.0.0.1", hostname="", macaddress="000a14010203")
    with _patch_client(AsyncMock()):
        with patch(_SEARCH, AsyncMock(return_value=[SIM_PLC])):
            discovered = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "dhcp"}, data=info
            )
        assert discovered["step_id"] == "discovery_confirm"

        result = await _run_discover_flow(hass)
        await hass.async_block_till_done()

    assert result["result"].unique_id == "00:0a:14:01:02:03"
    assert not hass.config_entries.flow.async_progress()


async def test_czech_install_gets_czech_sensor_names(hass: HomeAssistant) -> None:
    hass.config.language = "cs"
    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()

        names = {
            s.attributes.get("friendly_name") for s in hass.states.async_all("sensor")
        }
        assert any(n and n.endswith("Průměrná doba čtení") for n in names), names


async def test_unsupported_modules_are_reported_not_created(
    hass: HomeAssistant,
) -> None:
    """An untested PLC: unknown module codes -> a line at the end of setup + Repairs,
    no empty devices, and the diagnostics download carries the raw reads."""
    import dataclasses

    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import issue_registry as ir

    from custom_components.epsnet.diagnostics import async_get_config_entry_diagnostics
    from custom_components.epsnet.runtime_registry import lookup_runtime_model_info

    base = SYNTH_INVENTORY.devices[0]
    unknown = dataclasses.replace(
        base,
        key="unknown",
        runtime_index=30,
        slot_index=30,
        runtime_type_code=0x0D99,
        model_info=lookup_runtime_model_info(0x0D99),
    )
    inventory = dataclasses.replace(
        SYNTH_INVENTORY,
        devices=SYNTH_INVENTORY.devices + (unknown,),
        raw_reads=(("root", "00ff"),),
    )

    with _patch_client(AsyncMock()), patch(
        f"{_CLIENT}.discover_runtime_inventory", AsyncMock(return_value=inventory)
    ):
        result = await _run_discover_flow(hass)
        # not a question during setup: a line on the success screen + Repairs
        assert result["description"] == "read_only_spare_unsupported"
        assert result["description_placeholders"]["unsupported_codes"] == "0x0d99"
        assert result["description_placeholders"]["unsupported_count"] == "1"
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.state is ConfigEntryState.LOADED

        models = {
            d.model
            for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        }
        assert models and not any(m.startswith("Unknown") for m in models)

        issue = ir.async_get(hass).async_get_issue(
            DOMAIN, f"unsupported_modules_{entry.entry_id}"
        )
        assert issue is not None
        assert issue.translation_placeholders["codes"] == "0x0d99"

        diag = await async_get_config_entry_diagnostics(hass, entry)
        catalog = diag["catalog"]
        assert catalog["raw_reads"] == {"root": "00ff"}
        assert [d["runtime_type_code"] for d in catalog["unsupported_runtime_devices"]] == ["0x0d99"]


async def test_migration_drops_slot_identifiers_from_map_devices(hass: HomeAssistant) -> None:
    """4.1 -> 4.2: map devices keep only their map key; slot-only devices are kept."""
    from homeassistant.helpers import device_registry as dr
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=1, title="EPSNET",
        data={"name": "EPSNET", "host": "127.0.0.1", "port": 61682,
              "local_port": 61681, "scan_interval": 500},
    )
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    map_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{entry.entry_id}_runtime_40015382_04"),
                     (DOMAIN, f"{entry.entry_id}_sw_room_a")},
    )
    slot_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{entry.entry_id}_runtime_40015382_09")},
    )

    from custom_components.epsnet import async_migrate_entry

    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 2
    assert registry.async_get(map_device.id).identifiers == {
        (DOMAIN, f"{entry.entry_id}_sw_room_a")
    }
    assert registry.async_get(slot_device.id).identifiers == {
        (DOMAIN, f"{entry.entry_id}_runtime_40015382_09")
    }


async def test_discover_without_a_map_asks_for_the_pub_file(hass: HomeAssistant) -> None:
    """A PLC with no stored .pub must not create an entry."""

    async def _inventory(*_a, **_k):
        await asyncio.sleep(0)
        return SYNTH_INVENTORY

    async def _no_map(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", ())

    with patch.multiple(
        _CLIENT,
        discover_runtime_inventory=AsyncMock(side_effect=_inventory),
        async_fetch_pub_from_plc=AsyncMock(side_effect=_no_map),
        async_close=AsyncMock(),
    ):
        result = await _finish_progress(hass, await _pick_found_plc(hass))

    assert result["type"] == FlowResultType.MENU
    assert result["step_id"] == "no_map"
    assert result["menu_options"] == ["upload", "inventory_only"]
    assert result["description_placeholders"] == {
        "modules": str(len(SYNTH_INVENTORY.devices))
    }
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_no_map_can_continue_with_the_modules_only(hass: HomeAssistant) -> None:
    """Without a .pub the user can still create an entry (modules, no entities)."""

    async def _inventory(*_a, **_k):
        await asyncio.sleep(0)
        return SYNTH_INVENTORY

    async def _no_map(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", ())

    with patch.multiple(
        _CLIENT,
        discover_runtime_inventory=AsyncMock(side_effect=_inventory),
        async_fetch_pub_from_plc=AsyncMock(side_effect=_no_map),
        get_values=AsyncMock(return_value={}),
        get_point_values=AsyncMock(return_value={}),
        async_close=AsyncMock(),
    ):
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "inventory_only"}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["description"] == "read_only"
        await hass.async_block_till_done()

        entry = hass.config_entries.async_entries(DOMAIN)[0]
        assert entry.data["map"]["entries"] == []
        assert entry.state is ConfigEntryState.LOADED

        from custom_components.epsnet.diagnostics import async_get_config_entry_diagnostics

        diag = await async_get_config_entry_diagnostics(hass, entry)
        assert diag["map"]["entry_count"] == 0
        assert diag["catalog"]["groups"]


async def test_entry_without_a_map_or_a_program_layout_has_no_modules(hass: HomeAssistant) -> None:
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import issue_registry as ir
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="EPSNET",
        data={"name": "EPSNET", "host": "127.0.0.1", "port": 61682,
              "local_port": 61681, "scan_interval": 500},
    )
    entry.add_to_hass(hass)
    with _patch_client(AsyncMock()):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        # the modules are known from the PLC program's layout, which this PLC
        # does not give: no devices, and no config file is written yet
        assert not dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        assert hass.data[DOMAIN][entry.entry_id].config_path is None
        platforms = ("light.", "switch.", "binary_sensor.")
        assert not [s for s in hass.states.async_all() if s.entity_id.startswith(platforms)]
        assert ir.async_get(hass).async_get_issue(DOMAIN, f"no_variable_map_{entry.entry_id}")


def _patch_upload(text: str, tmp_path):
    """Stand in for HA's file_upload: the form's file id resolves to ``text``."""
    path = tmp_path / "upload.pub"
    path.write_text(text, encoding="utf-8")

    @contextlib.contextmanager
    def _process(_hass, _file_id):
        yield path

    return patch(
        "homeassistant.components.file_upload.process_uploaded_file", _process
    )


async def _open_reimport_file_form(hass: HomeAssistant) -> dict:
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.MENU
    # "apply_file" comes first once the PLC has a config file
    assert result["menu_options"][-4:] == ["reimport_plc", "reimport_file", "speed", "diagnostics"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "reimport_file"}
    )
    assert result["type"] == FlowResultType.FORM and result["step_id"] == "reimport_file"
    return result


async def test_reimport_from_a_file_replaces_the_map_in_the_same_entry(
    hass: HomeAssistant, tmp_path
) -> None:
    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        entity_ids = set(hass.states.async_entity_ids())
        assert entry.data["map"]["source"] == "plc"

        result = await _open_reimport_file_form(hass)
        with _patch_upload(EXACT_MODEL_FIXTURE, tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        assert result["type"] == FlowResultType.SHOW_PROGRESS
        assert result["progress_action"] == "match_file"
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    assert hass.config_entries.async_entries(DOMAIN) == [entry]
    assert entry.data["map"]["source"] == "file"
    assert set(hass.states.async_entity_ids()) == entity_ids


async def test_reimport_from_a_file_of_another_project_keeps_the_map(
    hass: HomeAssistant, tmp_path
) -> None:
    with _patch_plc_with_a_program_layout(FREE_NAMES):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        old_map = entry.data["map"]

        result = await _open_reimport_file_form(hass)
        with _patch_upload("unrelated_counter R W 100 INT PUB_INOUT\n", tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})

    assert result["type"] == FlowResultType.FORM and result["step_id"] == "reimport_file"
    assert result["errors"] == {"map_file": "pub_no_match"}
    assert entry.data["map"] == old_map


async def test_reimport_of_a_file_with_only_some_of_the_names_in_use_is_taken(
    hass: HomeAssistant, tmp_path
) -> None:
    """Lines left out of the same project's file: not "another project", even
    when no line that names a module is left."""
    own = "boiler_setpoint R F 200 REAL PUB_INOUT\n"

    with _patch_plc_with_a_program_layout(FREE_NAMES + own):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        assert len(entry.data["map"]["entries"]) == len(parse_pub_text(FREE_NAMES)) + 1

        # the same variable at another address is not the same project
        result = await _open_reimport_file_form(hass)
        with _patch_upload("boiler_setpoint R F 300 REAL PUB_INOUT\n", tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["errors"] == {"map_file": "pub_no_match"}

        with _patch_upload(own, tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    assert [e["name"] for e in entry.data["map"]["entries"]] == ["boiler_setpoint"]


async def test_only_devices_the_catalog_no_longer_has_can_be_deleted(
    hass: HomeAssistant,
) -> None:
    """A module can become another device (found by address, renamed in the
    program); what it was before must not stay undeletable."""
    from homeassistant.helpers import device_registry as dr

    from custom_components.epsnet import async_remove_config_entry_device

    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        registry = dr.async_get(hass)
        current = dr.async_entries_for_config_entry(registry, entry.entry_id)
        assert current
        for device in current:
            assert not await async_remove_config_entry_device(hass, entry, device)

        left_over = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, f"{entry.entry_id}_a_name_from_an_older_map")},
            name="Old name",
        )
        assert await async_remove_config_entry_device(hass, entry, left_over)
        await hass.config_entries.async_unload(entry.entry_id)


async def test_removing_the_entry_removes_its_repairs(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="EPSNET",
        data={"name": "EPSNET", "host": "127.0.0.1", "port": 61682,
              "local_port": 61681, "scan_interval": 500},
    )
    entry.add_to_hass(hass)
    with _patch_client(AsyncMock()):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    issues = ir.async_get(hass)
    ir.async_create_issue(
        hass, DOMAIN, f"map_changed_{entry.entry_id}", is_fixable=False,
        severity=ir.IssueSeverity.WARNING, translation_key="map_changed",
    )
    ir.async_create_issue(
        hass, DOMAIN, f"names_outdated_{entry.entry_id}_0000abcd", is_fixable=True,
        severity=ir.IssueSeverity.WARNING, translation_key="names_outdated",
    )
    assert issues.async_get_issue(DOMAIN, f"no_variable_map_{entry.entry_id}")

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert not [i for i in issues.issues.values() if i.domain == DOMAIN]


async def test_setup_file_naming_no_module_is_questioned_but_can_be_used(
    hass: HomeAssistant, tmp_path
) -> None:
    """At setup there is no working map to protect: say it, then let the user decide."""

    async def _no_map(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", ())

    with _patch_client(AsyncMock()), patch(
        f"{_CLIENT}.async_fetch_pub_from_plc", AsyncMock(side_effect=_no_map)
    ):
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        assert result["step_id"] == "no_map"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "upload"}
        )
        assert result["type"] == FlowResultType.FORM and result["step_id"] == "upload"
        with _patch_upload("unrelated_counter R W 100 INT PUB_INOUT\n", tmp_path):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
            assert result["progress_action"] == "match_file"
            result = await _finish_progress(hass, result)
        assert result["type"] == FlowResultType.MENU
        assert result["step_id"] == "file_no_match"
        assert result["menu_options"] == ["upload", "use_file"]

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "use_file"}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        # no module is named; the file's variable waits as a disabled entity
        assert result["description"] == "read_only_spare"
        assert result["description_placeholders"]["spare"] == "1"
        await hass.async_block_till_done()

    entry = result["result"]
    assert [e["name"] for e in entry.data["map"]["entries"]] == ["unrelated_counter"]


async def test_an_entry_on_a_file_naming_no_module_takes_another_such_file(
    hass: HomeAssistant, tmp_path
) -> None:
    """A program that publishes only its own variables: its user chose to use the
    file at setup, so a shorter one loaded later is not "another project"."""
    from homeassistant.helpers import entity_registry as er

    async def _no_map(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", ())

    both = "boiler_setpoint R F 200 REAL PUB_INOUT\nunrelated_counter R W 100 INT PUB_INOUT\n"
    with _patch_client(AsyncMock()), patch(
        f"{_CLIENT}.async_fetch_pub_from_plc", AsyncMock(side_effect=_no_map)
    ):
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "upload"}
        )
        with _patch_upload(both, tmp_path):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
            result = await _finish_progress(hass, result)
        assert result["step_id"] == "file_no_match"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "use_file"}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        entry = result["result"]
        registry = er.async_get(hass)
        variables = lambda: sorted(  # noqa: E731
            item.unique_id.removeprefix(f"{entry.entry_id}_")
            for item in er.async_entries_for_config_entry(registry, entry.entry_id)
            if "unrelated_counter" in item.unique_id or "boiler_setpoint" in item.unique_id
        )
        assert len(variables()) == 2

        result = await _open_reimport_file_form(hass)
        with _patch_upload("boiler_setpoint R F 200 REAL PUB_INOUT\n", tmp_path):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_configure(result["flow_id"])
        if result.get("step_id") == "reimport_done":
            # what the names change was shown: use them
            result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    assert [e["name"] for e in entry.data["map"]["entries"]] == ["boiler_setpoint"]
    # the variable left out was never enabled: its entity goes with it
    assert len(variables()) == 1 and "boiler_setpoint" in variables()[0]


FREE_NAMES = """
KitchenDoorButton X B 4 .0 BOOL PUB_OUT
HallTemperature X F 5 REAL PUB_OUT
BalconyLamp Y B 1 .0 BOOL PUB_OUT
HeatingSetpoint R F 200 REAL PUB_INOUT
"""


def _patch_plc_with_a_program_layout(stored: str = ""):
    """A PLC whose program places a wall switch, a relay module and a dimmer,
    and that stores no variable names (or those of ``stored``)."""
    from tests.test_program_entities import DIMMER, HOUSE, RELAY, WSB, _inventory, _layout

    inventory = _inventory(_layout(HOUSE), [WSB, RELAY, DIMMER])

    async def _scan(*_a, **_k):
        await asyncio.sleep(0)
        return inventory

    async def _no_map(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", parse_pub_text(stored) if stored else ())

    async def _get_values(entries, *_a, **_k):
        return {e.name: 0 for e in entries}

    return patch.multiple(
        _CLIENT,
        discover_runtime_inventory=AsyncMock(side_effect=_scan),
        async_fetch_pub_from_plc=AsyncMock(side_effect=_no_map),
        get_values=AsyncMock(side_effect=_get_values),
        get_point_values=AsyncMock(return_value={}),
        async_close=AsyncMock(),
    )


async def test_setup_with_a_file_of_free_names_names_the_inputs_and_outputs(
    hass: HomeAssistant, tmp_path
) -> None:
    """Names with no structure belong to the modules by address: the file is
    accepted without a question, and the summary says nothing can be switched."""
    from homeassistant.helpers import entity_registry as er

    with _patch_plc_with_a_program_layout():
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        assert result["step_id"] == "no_map"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "upload"}
        )
        with _patch_upload(FREE_NAMES, tmp_path):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
            result = await _finish_progress(hass, result)
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["description"] == "names_only_spare"
        await hass.async_block_till_done()

        entry = result["result"]
        registry = er.async_get(hass)
        names = {
            item.unique_id.removeprefix(f"{entry.entry_id}_"): item.original_name
            for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        }
        # an entity is its module and its input or output; the names are the
        # generic ones, whatever the program calls the variable at that place
        assert names["wsb2-40-1_up1"] == "Button 1 up"
        assert names["wsb2-40-1_temperature"] == "Temperature"
        assert names["sa2-012m-1_re1"] == "Relay 1"
        # a relay the program calls a lamp is written into the first file as a light
        assert registry.async_get("light.sa2_012m_2b3c_relay_1").unique_id == (
            f"{entry.entry_id}_sa2-012m-1_re1")
        assert registry.async_get("switch.sa2_012m_2b3c_relay_2") is not None
        assert sorted(hass.states.async_entity_ids("light")) == [
            "light.da2_22m_3c4d_output_1", "light.da2_22m_3c4d_output_2",
            "light.sa2_012m_2b3c_relay_1"]
        # the press of a wall button is named after the button
        assert registry.async_get("button.wsb2_40_1a2b_button_1_up_press").unique_id == (
            f"{entry.entry_id}_wsb2-40-1_up1_press")
        # the file says which variable is which input or output
        text = await _config_text(hass, entry)
        assert (
            "    - var: KitchenDoorButton\n      address: X 4.0\n      type: BOOL\n"
            "      access: read_only\n      channel: wsb2-40-1/up1\n"
        ) in text
        assert "  other:\n    - var: HeatingSetpoint\n      address: R 200\n" in text
        # the variable in the program's memory is offered, disabled, on the PLC's device
        setpoint = registry.async_get("number.cpu_heatingsetpoint")
        assert setpoint.unique_id == f"{entry.entry_id}_var:HeatingSetpoint"
        assert setpoint.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert hass.states.get("number.cpu_heatingsetpoint") is None
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_file_of_free_names_can_be_loaded_later(hass: HomeAssistant, tmp_path) -> None:
    """Set up without names, then the file: same entities, and its variables."""
    from homeassistant.helpers import entity_registry as er

    with _patch_plc_with_a_program_layout():
        result = await _finish_progress(hass, await _pick_found_plc(hass))
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "inventory_only"}
        )
        assert result["description"] == "read_only"
        await hass.async_block_till_done()
        entry = result["result"]
        registry = er.async_get(hass)

        def _registered() -> dict[str, tuple[str, str | None]]:
            return {
                item.unique_id: (item.entity_id, item.original_name)
                for item in er.async_entries_for_config_entry(registry, entry.entry_id)
            }

        before = _registered()
        up1 = f"{entry.entry_id}_wsb2-40-1_up1"
        assert before[up1][1] == "Button 1 up"
        assert "KitchenDoorButton" not in await _config_text(hass, entry)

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
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        after = _registered()
        # the file adds only the program's own variable, as an entity of its own
        assert after.keys() - before.keys() == {f"{entry.entry_id}_var:HeatingSetpoint"}
        # the relay the program calls a lamp is a light now, by the rules of the
        # file; every other entity is the one it was
        lamp = f"{entry.entry_id}_sa2-012m-1_re1"
        assert (before[lamp][0], after[lamp][0]) == (
            "switch.sa2_012m_2b3c_relay_1", "light.sa2_012m_2b3c_relay_1")
        assert {uid: after[uid][0] for uid in before if uid != lamp} == {
            uid: ids[0] for uid, ids in before.items() if uid != lamp
        }
        # names are the user's: loading the program's names changes none
        assert after[up1][1] == "Button 1 up"
        assert "channel: wsb2-40-1/up1" in await _config_text(hass, entry)
        await hass.config_entries.async_unload(entry.entry_id)


async def _config_text(hass: HomeAssistant, entry) -> str:
    from pathlib import Path

    path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
    return await hass.async_add_executor_job(path.read_text, "utf-8")


async def _change_config(
    hass: HomeAssistant, entry, old: str, new: str, *, rename_entity_ids: bool = False
) -> dict:
    """Edit the config file as a user would, then Configure -> apply."""
    from pathlib import Path

    path = Path(hass.data[DOMAIN][entry.entry_id].config_path)
    text = await _config_text(hass, entry)
    assert text.count(old) == 1, old
    await hass.async_add_executor_job(path.write_text, text.replace(old, new), "utf-8")
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["menu_options"][0] == "apply_file"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "apply_file"}
    )
    if result.get("step_id") == "apply_confirm":
        # what will change was shown: confirm it
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"rename_entity_ids": rename_entity_ids} if result["data_schema"].schema else {}
        )
    await hass.async_block_till_done()
    return result


PROGRAM_VARIABLES = FREE_NAMES + """
PartyMode R B 300 .2 BOOL PUB_INOUT
PumpRunHours R W 310 UINT PUB_INOUT
"""


async def _set_up_with_file(hass: HomeAssistant, tmp_path, text: str):
    result = await _finish_progress(hass, await _pick_found_plc(hass))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "upload"}
    )
    with _patch_upload(text, tmp_path):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
        )
        result = await _finish_progress(hass, result)
    assert result["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result["result"]


async def _enable(hass: HomeAssistant, entry, *entity_ids: str) -> None:
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    for entity_id in entity_ids:
        registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await hass.data[DOMAIN][entry.entry_id].coordinator.async_refresh()
    await hass.async_block_till_done()


async def test_an_enabled_program_variable_is_read_and_written(
    hass: HomeAssistant, tmp_path
) -> None:
    """A switch is the variable's value: on writes 1, off writes 0. A number sets it."""
    set_value = AsyncMock()
    with _patch_plc_with_a_program_layout(), patch(f"{_CLIENT}.set_value", set_value):
        entry = await _set_up_with_file(hass, tmp_path, PROGRAM_VARIABLES)
        # nothing of it is read or shown until the user enables it
        assert hass.states.get("switch.cpu_partymode") is None
        coordinator = hass.data[DOMAIN][entry.entry_id].coordinator
        assert "PartyMode" not in {e.name for e in coordinator.polled_state_entries()}

        await _enable(hass, entry, "switch.cpu_partymode", "number.cpu_pumprunhours")
        coordinator = hass.data[DOMAIN][entry.entry_id].coordinator
        assert {"PartyMode", "PumpRunHours"} <= {
            e.name for e in coordinator.polled_state_entries()
        }
        assert hass.states.get("switch.cpu_partymode").state == "off"
        assert hass.states.get("number.cpu_heatingsetpoint") is None  # still disabled

        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": "switch.cpu_partymode"}, blocking=True
        )
        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": "switch.cpu_partymode"}, blocking=True
        )
        await hass.services.async_call(
            "number", "set_value",
            {"entity_id": "number.cpu_pumprunhours", "value": 1200}, blocking=True,
        )
        written = [(call.args[0].name, call.args[1]) for call in set_value.await_args_list]
        assert written == [
            ("PartyMode", True), ("PartyMode", False), ("PumpRunHours", 1200)
        ]
        assert isinstance(written[2][1], int)
        state = hass.states.get("number.cpu_pumprunhours")
        assert (state.attributes["min"], state.attributes["max"], state.attributes["step"]) == (
            0, 65535, 1)
        await hass.config_entries.async_unload(entry.entry_id)


TIME_DATE_TEXT_VARIABLES = FREE_NAMES + """
StairsDelay R L 400 TIME PUB_INOUT
WakeUp R L 404 TIME PUB_INOUT
PumpRunTime R L 408 TIME PUB_OUT
FilterChanged R D 416 DATE PUB_INOUT
LastAlarm R D 424 DT PUB_INOUT
LastAlarmText R B 500 STRING[20] PUB_INOUT
"""


async def test_time_date_and_text_variables_are_shown_and_set(
    hass: HomeAssistant, tmp_path
) -> None:
    """A TIME variable is a duration, or a time of day when a rule of the
    config file says so."""
    await hass.config.async_set_time_zone("Europe/Prague")
    values = {
        "StairsDelay": 90_500,  # milliseconds
        "WakeUp": 6 * 3_600_000 + 30 * 60_000,
        "PumpRunTime": 86_400_000,  # 24:00:00, the end of the day
        "FilterChanged": 1431302400.0,  # seconds since 1970, the PLC's local time
        "LastAlarm": 1795348017.0,
        "LastAlarmText": "Chyba čidla",
    }

    async def _get_values(entries, *_a, **_k):
        return {e.name: values.get(e.name, 0) for e in entries}

    set_value = AsyncMock()
    with _patch_plc_with_a_program_layout(), patch(f"{_CLIENT}.set_value", set_value), patch(
        f"{_CLIENT}.get_values", AsyncMock(side_effect=_get_values)
    ):
        from homeassistant.helpers import entity_registry as er

        entry = await _set_up_with_file(hass, tmp_path, TIME_DATE_TEXT_VARIABLES)
        registry = er.async_get(hass)
        created = {
            item.entity_id
            for item in er.async_entries_for_config_entry(registry, entry.entry_id)
            if item.unique_id.startswith(f"{entry.entry_id}_var:")
        }
        assert created == {
            "number.cpu_heatingsetpoint",  # of the names the other tests use
            "number.cpu_stairsdelay",
            "number.cpu_wakeup",
            "sensor.cpu_pumpruntime",
            "date.cpu_filterchanged",
            "datetime.cpu_lastalarm",
            "sensor.cpu_lastalarmtext",
        }
        assert hass.states.get("number.cpu_stairsdelay") is None  # all start disabled

        result = await _change_config(
            hass, entry, "  rules:\n",
            "  rules:\n    - match: WakeUp\n      ha_type: time\n"
            "    - match: \"pump*\"\n      ha_type: time\n",
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        # the same entity, now of another kind
        assert registry.async_get("number.cpu_wakeup") is None
        assert registry.async_get("time.cpu_wakeup").unique_id == f"{entry.entry_id}_var:WakeUp"

        await _enable(
            hass, entry,
            "number.cpu_stairsdelay",
            "time.cpu_wakeup",
            "sensor.cpu_pumpruntime",
            "date.cpu_filterchanged",
            "datetime.cpu_lastalarm",
            "sensor.cpu_lastalarmtext",
        )
        delay = hass.states.get("number.cpu_stairsdelay")
        assert (delay.state, delay.attributes["unit_of_measurement"]) == ("90.5", "s")
        assert hass.states.get("time.cpu_wakeup").state == "06:30:00"
        # 24:00:00 is shown as the last second of the day
        assert hass.states.get("sensor.cpu_pumpruntime").state == "23:59:59"
        assert hass.states.get("date.cpu_filterchanged").state == "2015-05-11"
        # 11:46:57 in the PLC is 11:46:57 in Home Assistant's time zone
        assert hass.states.get("datetime.cpu_lastalarm").state == "2026-11-22T10:46:57+00:00"
        assert hass.states.get("sensor.cpu_lastalarmtext").state == "Chyba čidla"

        await hass.services.async_call(
            "number", "set_value",
            {"entity_id": "number.cpu_stairsdelay", "value": 120}, blocking=True,
        )
        await hass.services.async_call(
            "time", "set_value",
            {"entity_id": "time.cpu_wakeup", "time": "07:15:00"}, blocking=True,
        )
        await hass.services.async_call(
            "date", "set_value",
            {"entity_id": "date.cpu_filterchanged", "date": "2026-11-26"}, blocking=True,
        )
        await hass.services.async_call(
            "datetime", "set_value",
            {"entity_id": "datetime.cpu_lastalarm", "datetime": "2026-11-26T08:00:00+01:00"},
            blocking=True,
        )
        written = [(call.args[0].name, call.args[1]) for call in set_value.await_args_list]
        assert written == [
            ("StairsDelay", 120_000),
            ("WakeUp", 26_100_000),
            ("FilterChanged", 1795651200.0),
            ("LastAlarm", 1795680000.0),
        ]
        assert isinstance(written[0][1], int) and isinstance(written[1][1], int)
        assert hass.states.get("time.cpu_wakeup").state == "07:15:00"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_a_variable_the_program_drops_takes_its_unused_entity_along(
    hass: HomeAssistant, tmp_path
) -> None:
    """A never-enabled entity has nothing to lose; one the user enabled stays."""
    from homeassistant.helpers import entity_registry as er

    with _patch_plc_with_a_program_layout(), patch(f"{_CLIENT}.set_value", AsyncMock()):
        entry = await _set_up_with_file(hass, tmp_path, PROGRAM_VARIABLES)
        await _enable(hass, entry, "switch.cpu_partymode")
        registry = er.async_get(hass)
        assert registry.async_get("number.cpu_pumprunhours") is not None

        # the next program publishes neither of the two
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

        assert registry.async_get("number.cpu_pumprunhours") is None
        assert registry.async_get("switch.cpu_partymode") is not None
        assert registry.async_get("number.cpu_heatingsetpoint") is not None  # still published
        await hass.config_entries.async_unload(entry.entry_id)


async def test_update_speed_shows_measurements_and_checks_the_range(
    hass: HomeAssistant,
) -> None:
    import voluptuous as vol

    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "speed"}
        )
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] in ("speed", "speed_unmeasured")
        if result["step_id"] == "speed":
            assert set(result["description_placeholders"]) == {
                "values", "read_ms", "cycle_ms", "fast_inputs"
            }
        with pytest.raises(vol.Invalid):
            result["data_schema"]({"scan_interval": 300_001, "fast_scan_interval": 100})

        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"scan_interval": 200, "fast_scan_interval": 0}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    assert (entry.data["scan_interval"], entry.data["fast_scan_interval"]) == (200, 0)


async def test_diagnostics_download_hides_names_until_told_otherwise(
    hass: HomeAssistant,
) -> None:
    from custom_components.epsnet.diagnostics import async_get_config_entry_diagnostics

    with _patch_client(AsyncMock()):
        await _run_discover_flow(hass)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        assert (await async_get_config_entry_diagnostics(hass, entry))["names_anonymized"]

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "diagnostics"}
        )
        assert result["type"] == FlowResultType.FORM and result["step_id"] == "diagnostics"
        # ticked the first time
        assert result["data_schema"]({}) == {"anonymize_diagnostics": True}

        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"anonymize_diagnostics": False}
        )
        assert result["step_id"] == "diagnostics_download"
        link = result["description_placeholders"]["link"]
        assert link.startswith(
            f'<a href="/api/diagnostics/config_entry/{entry.entry_id}?authSig='
        )
        assert 'target="_blank"' in link  # else the frontend navigates instead
        result = await hass.config_entries.options.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # the choice is kept, and the integration was not reloaded for it
        assert entry.data["anonymize_diagnostics"] is False
        assert entry.state is ConfigEntryState.LOADED
        assert not (await async_get_config_entry_diagnostics(hass, entry))["names_anonymized"]

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "diagnostics"}
        )
        assert result["data_schema"]({}) == {"anonymize_diagnostics": False}


async def test_entries_from_before_keep_the_fast_lane_off(hass: HomeAssistant) -> None:
    """An entry that never stored the setting is not switched to the new default."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN, version=4, minor_version=2, title="EPSNET",
        data={"name": "EPSNET", "host": "127.0.0.1", "port": 61682,
              "local_port": 61681, "scan_interval": 500},
    )
    entry.add_to_hass(hass)
    with _patch_client(AsyncMock()):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert not hass.data[DOMAIN][entry.entry_id].coordinator.fast_lane_active


# -- The PLC got a new program: the "names are from the previous program" notice --

_CHECKSUM = "custom_components.epsnet.program_watch.read_program_checksum"


def _watcher(hass: HomeAssistant, entry):
    from custom_components.epsnet.program_watch import ProgramWatcher

    runtime = hass.data[DOMAIN][entry.entry_id]
    return ProgramWatcher(hass, entry, runtime.client, runtime.coordinator, runtime.catalog)


def _names_issue(hass: HomeAssistant, entry):
    """The entry's one "names are from the previous program" notice, or None."""
    from homeassistant.helpers import issue_registry as ir

    found = [
        issue for (domain, issue_id), issue in ir.async_get(hass).issues.items()
        if domain == DOMAIN and issue_id.startswith(f"names_outdated_{entry.entry_id}_")
    ]
    assert len(found) <= 1
    return found[0] if found else None


async def _open_names_repair(hass: HomeAssistant, entry) -> tuple:
    manager = hass.data["repairs"]["flow_manager"]
    result = await manager.async_init(
        DOMAIN, data={"issue_id": _names_issue(hass, entry).issue_id}
    )
    assert result["type"] == FlowResultType.MENU
    return manager, result


async def _finish_repair_progress(hass: HomeAssistant, manager, result: dict) -> dict:
    assert result["type"] == FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    return await manager.async_configure(result["flow_id"])


async def test_names_remember_their_program_and_a_new_one_raises_a_notice(
    hass: HomeAssistant,
) -> None:
    with _patch_client(AsyncMock()), patch(_CHECKSUM, AsyncMock(return_value=0x1111)):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        assert entry.data["map"]["program_checksum"] == 0x1111
        watcher = _watcher(hass, entry)

        watcher.check_names(0x1111)  # the program the names were loaded for
        assert _names_issue(hass, entry) is None

        watcher.check_names(0x2222)
        issue = _names_issue(hass, entry)
        assert issue.is_fixable and issue.translation_key == "names_outdated"
        assert issue.data == {"entry_id": entry.entry_id, "program_checksum": 0x2222}

        # ignored: stays ignored for this program, also when it is seen again
        from homeassistant.helpers import issue_registry as ir

        ir.async_ignore_issue(hass, DOMAIN, issue.issue_id, True)
        watcher.check_names(0x2222)
        assert _names_issue(hass, entry).dismissed_version is not None
        # yet another program: a notice of its own, and the old one is gone
        watcher.check_names(0x3333)
        issue = _names_issue(hass, entry)
        assert issue.dismissed_version is None and issue.data["program_checksum"] == 0x3333

        watcher.check_names(0x1111)  # the old program is back
        assert _names_issue(hass, entry) is None


async def test_names_stored_before_take_the_current_program(hass: HomeAssistant) -> None:
    """Names without a checksum (older versions) are not called out of date."""
    with _patch_client(AsyncMock()):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        assert entry.data["map"]["program_checksum"] is None  # could not be read

        _watcher(hass, entry).check_names(0x2222)
        assert _names_issue(hass, entry) is None
        assert entry.data["map"]["program_checksum"] == 0x2222


async def test_reconfigure_changes_the_connection_and_loads_the_entry_again(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    with _patch_client(AsyncMock()):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        before = hass.data[DOMAIN][entry.entry_id]
        # Home Assistant loads an entry again after Reconfigure only when the
        # entry has no update listener of its own
        assert entry.update_listeners == []

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
        )
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "reconfigure")
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "127.0.0.2", "port": 61682, "local_port": 61683}
        )
        assert (result["type"], result["reason"]) == (
            FlowResultType.ABORT, "reconfigure_successful",
        )
        await hass.async_block_till_done()

        assert (entry.data["host"], entry.data["local_port"]) == ("127.0.0.2", 61683)
        assert entry.state is ConfigEntryState.LOADED
        assert hass.data[DOMAIN][entry.entry_id] is not before
        assert "update listener" not in caplog.text


async def test_keeping_the_names_from_the_notice(hass: HomeAssistant) -> None:
    with _patch_client(AsyncMock()), patch(_CHECKSUM, AsyncMock(return_value=0x1111)):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        names = entry.data["map"]["entries"]
        _watcher(hass, entry).check_names(0x2222)

        manager, result = await _open_names_repair(hass, entry)
        # the names came from the PLC, so the file is not asked for
        assert (result["step_id"], result["menu_options"]) == ("init", ["reimport_plc", "keep"])
        result = await manager.async_configure(result["flow_id"], {"next_step_id": "keep"})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        assert _names_issue(hass, entry) is None
        assert entry.data["map"]["program_checksum"] == 0x2222
        assert entry.data["map"]["entries"] == names
        _watcher(hass, entry).check_names(0x2222)
        assert _names_issue(hass, entry) is None


async def test_reloading_the_names_from_the_notice_shows_what_changed(
    hass: HomeAssistant,
) -> None:
    from dataclasses import replace

    from homeassistant.helpers import issue_registry as ir

    checksum = AsyncMock(return_value=0x1111)
    extra = replace(SYNTH_ENTRIES[0], name=SYNTH_ENTRIES[0].name + "_added")
    # one variable more, and the last one now sits elsewhere in the PLC's memory
    moved = replace(SYNTH_ENTRIES[-1], address=SYNTH_ENTRIES[-1].address + 1000)

    async def _fetch_new(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", SYNTH_ENTRIES[:-1] + (moved, extra))

    with _patch_client(AsyncMock()), patch(_CHECKSUM, checksum):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        checksum.return_value = 0x2222
        _watcher(hass, entry).check_names(0x2222)

        manager, result = await _open_names_repair(hass, entry)
        result = await manager.async_configure(
            result["flow_id"], {"next_step_id": "reimport_plc"}
        )
        # unchanged names: said so, and the entry is left running
        result = await _finish_repair_progress(hass, manager, result)
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "done_unchanged")
        assert result["description_placeholders"]["variables"] == str(len(SYNTH_ENTRIES))
        result = await manager.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert _names_issue(hass, entry) is None
        assert entry.data["map"]["program_checksum"] == 0x2222

        # the next program adds a variable
        checksum.return_value = 0x3333
        _watcher(hass, entry).check_names(0x3333)
        manager, result = await _open_names_repair(hass, entry)
        with patch(_CLIENT + ".async_fetch_pub_from_plc", AsyncMock(side_effect=_fetch_new)):
            result = await manager.async_configure(
                result["flow_id"], {"next_step_id": "reimport_plc"}
            )
            result = await _finish_repair_progress(hass, manager, result)
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "done_changed")
        assert result["description_placeholders"] == {
            "variables": str(len(SYNTH_ENTRIES) + 1), "added": "1", "removed": "0", "moved": "1",
        }
        result = await manager.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        assert _names_issue(hass, entry) is None
        assert len(entry.data["map"]["entries"]) == len(SYNTH_ENTRIES) + 1
        assert entry.data["map"]["program_checksum"] == 0x3333
        # the outcome was shown in the dialog; no second notice about it
        assert ir.async_get(hass).async_get_issue(DOMAIN, f"map_changed_{entry.entry_id}") is None


async def test_notice_reload_when_the_plc_is_in_use_or_stores_no_names(
    hass: HomeAssistant, tmp_path
) -> None:
    from custom_components.epsnet.epsnet_udp import PlcBusyError

    async def _busy(*_a, **_k):
        await asyncio.sleep(0)
        raise PlcBusyError("in use")

    async def _nothing(*_a, **_k):
        await asyncio.sleep(0)
        return ("SIM PLC", ())

    checksum = AsyncMock(return_value=0x1111)
    with _patch_client(AsyncMock()), patch(_CHECKSUM, checksum):
        entry = (await _run_discover_flow(hass))["result"]
        await hass.async_block_till_done()
        names = entry.data["map"]["entries"]
        checksum.return_value = 0x2222
        _watcher(hass, entry).check_names(0x2222)
        manager, result = await _open_names_repair(hass, entry)

        with patch(_CLIENT + ".async_fetch_pub_from_plc", AsyncMock(side_effect=_busy)):
            result = await manager.async_configure(
                result["flow_id"], {"next_step_id": "reimport_plc"}
            )
            result = await _finish_repair_progress(hass, manager, result)
        assert (result["step_id"], result["menu_options"]) == (
            "init_plc_busy", ["reimport_plc", "keep"],
        )

        with patch(_CLIENT + ".async_fetch_pub_from_plc", AsyncMock(side_effect=_nothing)):
            result = await manager.async_configure(
                result["flow_id"], {"next_step_id": "reimport_plc"}
            )
            result = await _finish_repair_progress(hass, manager, result)
        # the PLC stores none (any more): now the new program's file is asked for
        assert (result["step_id"], result["menu_options"]) == (
            "init_no_map", ["reimport_file", "keep"],
        )
        assert entry.data["map"]["entries"] == names and _names_issue(hass, entry) is not None

        result = await manager.async_configure(
            result["flow_id"], {"next_step_id": "reimport_file"}
        )
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "reimport_file")
        with _patch_upload(EXACT_MODEL_FIXTURE, tmp_path):
            result = await manager.async_configure(
                result["flow_id"], {"map_file": "0123456789abcdef0123456789abcdef"}
            )
            result = await _finish_repair_progress(hass, manager, result)
        assert result["step_id"] == "done_unchanged"
        result = await manager.async_configure(result["flow_id"], {})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert _names_issue(hass, entry) is None
        assert (entry.data["map"]["source"], entry.data["map"]["program_checksum"]) == ("file", 0x2222)

        # names from a file: the next notice asks for the file straight away
        _watcher(hass, entry).check_names(0x3333)
        manager, result = await _open_names_repair(hass, entry)
        assert result["menu_options"] == ["reimport_file", "keep"]

