"""EPSNET Home Assistant integration."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from pathlib import Path

from .catalog import EntityCatalog, unsupported_module_summary
from .client import EpsnetClient
from .const import (
    ISSUE_TRACKER_URL,
    CONF_HOST,
    CONF_LOCAL_PORT,
    CONF_MAP,
    CONF_MAP_PATH,
    CONF_NAME,
    CONF_PORT,
    CONF_FAST_SCAN_INTERVAL,
    CONF_SCAN_INTERVAL,
    DEFAULT_LOCAL_PORT,
    DEFAULT_PORT,
    DIAGNOSTIC_DIRECTORY,
    DOMAIN,
    DEFAULT_FAST_SCAN_INTERVAL,
    LEGACY_DEFAULT_SCAN_INTERVAL_SECONDS,
    MERGED_CATALOG_BASENAME,
    SUPPORTED_PLATFORMS,
)
from .diagnostics import build_catalog_snapshot, write_catalog_snapshot
from .epsnet_udp import EpsnetError, EpsnetUdpClient
from .map_sources import deserialize_entries
from .models import PubEntry
from .pubfile import PubFileParseError, load_pub_entries

LOGGER = logging.getLogger(__name__)


def _legacy_scan_interval_to_milliseconds(value: object | None) -> int:
    """Convert pre-v3 stored seconds to the new millisecond config value."""
    legacy_seconds = (
        LEGACY_DEFAULT_SCAN_INTERVAL_SECONDS if value is None else max(0, int(value))
    )
    if legacy_seconds == 0:
        return 0
    return legacy_seconds * 1000


@dataclass(slots=True)
class EpsnetRuntimeData:
    """Runtime objects shared between Home Assistant platforms."""

    catalog: EntityCatalog
    client: EpsnetClient
    coordinator: object
    artifact_path: str
    pub_enrichment_active: bool
    # the config file; None while it could not be written yet
    config_path: str | None = None
    # the config that is applied, and what keeps it and Home Assistant alike
    config: object = None
    sync: object = None


def _registry_identifiers(entry_id: str, *keys: str) -> set[tuple[str, str]]:
    return {(DOMAIN, f"{entry_id}_{key}") for key in keys}


def _async_register_devices(hass, *, entry_id: str, catalog: EntityCatalog) -> None:
    """Every module of the config file is a device, also one without entities."""
    from homeassistant.helpers import device_registry as dr

    device_registry = dr.async_get(hass)
    for device in catalog.devices_by_key.values():
        device_registry.async_get_or_create(
            config_entry_id=entry_id,
            identifiers=_registry_identifiers(entry_id, device.key),
            manufacturer=device.manufacturer or None,
            model=device.model or None,
            name=device.name,
        )


def _async_update_no_map_issue(
    hass, entry, catalog: EntityCatalog, *, has_map: bool
) -> None:
    """Raise (or clear) a Repairs notice when the entry has no variable map."""
    from homeassistant.helpers import issue_registry as ir

    issue_id = f"no_variable_map_{entry.entry_id}"
    if has_map:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    from_program = sum(1 for e in catalog.entities if e.from_program)
    if from_program:
        LOGGER.warning(
            "No published-variable map for %s: %d module channels placed from the PLC "
            "program, named by module and controlled only as far as the PLC program allows",
            entry.title,
            from_program,
        )
    else:
        LOGGER.warning(
            "No published-variable map for %s: modules are listed without entities",
            entry.title,
        )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="no_variable_map_read_only" if from_program else "no_variable_map",
        translation_placeholders={"count": str(len(catalog.runtime_inventory.devices))},
    )


def _async_remove_what_was_before_the_file(hass, entry, catalog: EntityCatalog) -> None:
    """Drop the entities and devices of a version that had no config file.

    With the file an entity is identified by its module and its input or
    output, no longer by a variable's name or a place on the bus. The entities
    made before are no longer provided; left behind they would also hold the
    entity IDs the new ones should get. Done once, when the file is first
    written for an entry. Variables keep their entities: those are identified
    by the variable's name as before.
    """
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    from .sensor import POLL_METRIC_KEYS

    registry = er.async_get(hass)
    kept = {f"{entry.entry_id}_{spec.key}" for spec in catalog.entities}
    kept |= {f"{entry.entry_id}_{key}" for key in POLL_METRIC_KEYS}
    removed = 0
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.unique_id not in kept:
            registry.async_remove(item.entity_id)
            removed += 1
    devices = dr.async_get(hass)
    current = _registry_identifiers(entry.entry_id, *catalog.devices_by_key)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if device.identifiers & current:
            continue
        if not er.async_entries_for_device(registry, device.id, include_disabled_entities=True):
            devices.async_remove_device(device.id)
    if removed:
        LOGGER.warning(
            "%s: %d entities of the version before the config file were removed; "
            "the modules' entities are created again under new entity IDs",
            entry.title,
            removed,
        )


def _async_remove_replaced_entities(hass, entry, catalog: EntityCatalog) -> None:
    """Drop registry entries of entities that are now of another kind.

    An output without command variables is a switch or a light that acts on
    the output itself, where earlier versions showed a sensor; with command
    variables in the map it is a sensor again, beside the light or switch they
    give. The entity keeps its identity but not its kind, so the old one would
    stay behind as "no longer provided".
    """
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    platform_of = {f"{entry.entry_id}_{spec.key}": spec.platform for spec in catalog.entities}
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        platform = platform_of.get(item.unique_id)
        if platform is not None and platform != item.domain:
            LOGGER.info("Removing %s: it is a %s now", item.entity_id, platform)
            registry.async_remove(item.entity_id)


def _async_remove_unused_variable_entities(hass, entry, catalog: EntityCatalog) -> None:
    """Drop the never-enabled entities of variables the program no longer publishes.

    A variable's entity is created disabled. One the user never enabled has no
    history and no settings, so when its variable goes (another program, a
    renamed variable) nothing is lost with it. One the user enabled stays, as
    any entity that is no longer provided.
    """
    from homeassistant.helpers import entity_registry as er

    from .catalog import PROGRAM_VARIABLE_KEY_PREFIX

    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_{PROGRAM_VARIABLE_KEY_PREFIX}"
    current = {f"{entry.entry_id}_{spec.key}" for spec in catalog.entities if spec.variable}
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if (
            item.unique_id.startswith(prefix)
            and item.unique_id not in current
            and item.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        ):
            registry.async_remove(item.entity_id)


def _log_shared_addresses(entry) -> None:
    from .diagnostics import map_shared_addresses

    shared = map_shared_addresses(entry.data.get(CONF_MAP))
    if shared:
        LOGGER.warning(
            "%s: %d input/output bit(s) have more than one name in the variable map "
            "(e.g. %s: %s); those entities show the same channel. Check the .pub export",
            entry.title,
            len(shared),
            shared[0]["address"],
            ", ".join(shared[0]["pub_entries"]),
        )


def _async_update_unsupported_issue(hass, entry, catalog: EntityCatalog) -> None:
    """Raise (or clear) a Repairs notice listing modules with no definition yet.

    Unknown modules get no device and no entities, so without this notice a
    user on an untested PLC would just see an empty integration.
    """
    from homeassistant.helpers import issue_registry as ir

    issue_id = f"unsupported_modules_{entry.entry_id}"
    count, codes = unsupported_module_summary(catalog)
    if not count:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    LOGGER.warning(
        "%d module(s) on the PLC bus are not supported yet (%s); they get no "
        "entities. Please report them at %s with the diagnostics download",
        count,
        codes,
        ISSUE_TRACKER_URL,
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        learn_more_url=ISSUE_TRACKER_URL,
        translation_key="unsupported_modules",
        translation_placeholders={
            "count": str(count),
            "codes": codes,
            "issue_url": ISSUE_TRACKER_URL,
        },
    )


def _async_update_modules_issue(hass, entry, config, inventory) -> None:
    """Raise (or clear) a Repairs notice about modules the config file lacks.

    A module put on the bus later, or one that replaced another, is in the
    PLC program but not in the file, so it has no entities until the file is
    applied, which adds it.
    """
    from homeassistant.helpers import issue_registry as ir

    from .file_catalog import place_modules

    issue_id = f"modules_not_in_file_{entry.entry_id}"
    in_file = {
        (module.type, module.cib_address or f"@{module.position}") for module in config.modules
    }
    missing = [
        f"{module.info.model} {module.cib_address or module.position}"
        for module in place_modules(inventory.program_layout)
        if module.place not in in_file
    ]
    if not missing:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    LOGGER.warning(
        "%s: %d module(s) of the PLC are not in the config file (%s); "
        "Configure -> Apply the config file adds them",
        entry.title,
        len(missing),
        ", ".join(missing),
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="modules_not_in_file",
        translation_placeholders={"count": str(len(missing)), "modules": ", ".join(missing)},
    )


def _resolve_entry_map(entry) -> tuple[tuple[PubEntry, ...], str, str | None]:
    """Return (entries, source_label, plc_ident) for a config entry.

    Prefers the frozen map persisted by the config flow (v4+); falls back to a
    legacy on-disk ``.pub`` path (pre-v4 entries) so existing installs keep
    working without a forced re-configure.
    """
    blob = entry.data.get(CONF_MAP)
    if isinstance(blob, dict) and blob.get("entries") is not None:
        entries = deserialize_entries(blob["entries"])
        return entries, str(blob.get("source", "plc")), blob.get("plc_ident")

    raw_map_path = str(entry.data.get(CONF_MAP_PATH, "")).strip()
    if raw_map_path:
        map_path = Path(raw_map_path).expanduser()
        try:
            return load_pub_entries(map_path), "file", None
        except FileNotFoundError:
            LOGGER.warning(
                "Configured `.pub` file %s is unavailable; modules listed without entities",
                map_path,
            )
        except PubFileParseError as err:
            LOGGER.warning(
                "Configured `.pub` file %s is invalid (%s); modules listed without entities",
                map_path,
                err,
            )
    return (), "none", None


def _drop_slot_identifiers(hass, entry) -> None:
    """Remove the CIB-slot identifier from devices that also have a map key.

    Up to 4.1 a device from the variable map carried two identifiers: its map
    key and the CIB slot it was paired with. The pairing is now exact and can
    differ from the earlier guess, so a map device keeps only its map key;
    otherwise its new slot identifier could collide with the device that held
    that slot before. Entities are keyed by variable name and are unaffected.
    """
    from homeassistant.helpers import device_registry as dr

    registry = dr.async_get(hass)
    slot_prefix = f"{entry.entry_id}_runtime_"
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        kept = {
            identifier
            for identifier in device.identifiers
            if not (identifier[0] == DOMAIN and identifier[1].startswith(slot_prefix))
        }
        if kept and kept != device.identifiers:
            registry.async_update_device(device.id, new_identifiers=kept)


def fast_lane_entries(
    catalog: EntityCatalog, enabled: frozenset[str] = frozenset()
) -> tuple[PubEntry, ...]:
    """What is read on the fast lane: the on/off inputs (buttons, motion
    sensors, contacts), and the variables a rule of the config file puts there.

    ``enabled``: keys of entities the user enabled; a variable's entity starts
    disabled, and is read only once it is enabled.
    """
    fast_names = {
        spec.state_name
        for spec in catalog.entities
        if (spec.platform == "binary_sensor" and not spec.variable and spec.enabled_by_default)
        or (spec.fast and (spec.enabled_by_default or spec.key in enabled))
    }
    return tuple(e for e in catalog.state_entries() if e.name in fast_names)


def _enabled_keys(hass, entry) -> frozenset[str]:
    """Keys of this entry's entities that are enabled in Home Assistant."""
    from homeassistant.helpers import entity_registry as er

    prefix = f"{entry.entry_id}_"
    return frozenset(
        item.unique_id.removeprefix(prefix)
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if item.disabled_by is None
    )


async def async_migrate_entry(hass, entry) -> bool:
    """Migrate older config entries to the EPSNET-only schema."""
    if entry.version > 4:
        return False
    if entry.version < 4 and not _migrate_to_v4(hass, entry):
        return False
    if getattr(entry, "minor_version", 1) < 2:
        _drop_slot_identifiers(hass, entry)
        hass.config_entries.async_update_entry(entry, minor_version=2)
    return True


def _migrate_to_v4(hass, entry) -> bool:
    updated_data = dict(entry.data)
    updated_version = entry.version

    if updated_version < 2:
        legacy_transport = updated_data.get("transport")
        if legacy_transport not in {None, "epsnet"}:
            LOGGER.error(
                "EPSNET config entry %s still uses the removed gateway transport; "
                "re-create it with direct EPSNET settings.",
                entry.entry_id,
            )
            return False
        updated_data.pop("transport", None)
        updated_data.setdefault(CONF_PORT, DEFAULT_PORT)
        updated_data.setdefault(CONF_LOCAL_PORT, DEFAULT_LOCAL_PORT)
        updated_data.setdefault(CONF_NAME, entry.title)
        updated_version = 2

    if updated_version < 3:
        updated_data[CONF_SCAN_INTERVAL] = _legacy_scan_interval_to_milliseconds(
            updated_data.get(CONF_SCAN_INTERVAL)
        )
        updated_version = 3

    if updated_version < 4:
        # v4 introduces the frozen map blob (CONF_MAP). Pre-v4 entries keep their
        # legacy CONF_MAP_PATH; _resolve_entry_map falls back to it. No network
        # here -- the map is (re-)imported via the config/options flow instead.
        updated_version = 4

    hass.config_entries.async_update_entry(
        entry, data=updated_data, version=updated_version
    )
    return True


async def async_setup_entry(hass, entry) -> bool:
    """Set up EPSNET from a config entry."""
    from homeassistant.exceptions import ConfigEntryNotReady

    from .config_store import async_record_changes, async_resolve_config, async_write_pending
    from .config_sync import ConfigSync, async_catch_up
    from .coordinator import EpsnetDataCoordinator
    from .file_catalog import build_file_catalog

    host = str(entry.data[CONF_HOST])
    port = int(entry.data[CONF_PORT])
    local_port = int(entry.data.get(CONF_LOCAL_PORT, DEFAULT_LOCAL_PORT))

    # an entry from before the names were stored reads them from a file
    entries, map_source, _plc_ident = await hass.async_add_executor_job(
        _resolve_entry_map, entry
    )
    resolved_map_path: str | None = map_source if entries else None

    client = EpsnetUdpClient(host, port, local_port=local_port)
    try:
        # IDENTITY is always scanned live (device registration + address match);
        # ADDRESSES come from the frozen map persisted at setup -- no PLC map
        # re-fetch at runtime, so startup never contends for the exclusive session.
        inventory = await client.discover_runtime_inventory()

        resolved = await async_resolve_config(
            hass, entry, inventory.program_layout, entries
        )
        catalog = build_file_catalog(resolved.config, inventory)
        _async_update_unsupported_issue(hass, entry, catalog)
        _async_update_modules_issue(hass, entry, resolved.config, inventory)
        if resolved.created:
            _async_remove_what_was_before_the_file(hass, entry, catalog)
        _async_remove_replaced_entities(hass, entry, catalog)
        _async_remove_unused_variable_entities(hass, entry, catalog)
        config = resolved.config
        if resolved.path is not None:
            await async_write_pending(hass, entry)
            changes = async_catch_up(hass, entry, config, catalog)
            if changes:
                from .config_edit import apply_changes

                await async_record_changes(hass, entry, changes)
                config = apply_changes(config, changes)
                catalog = build_file_catalog(config, inventory)
        _log_shared_addresses(entry)
        _async_update_no_map_issue(hass, entry, catalog, has_map=bool(entries))
        if entries and not catalog.devices_by_key:
            LOGGER.warning(
                "Configured `.pub` file %s did not match any live discovered devices; "
                "continuing with runtime-only inventory mode",
                resolved_map_path,
            )
        artifact_path = Path(
            hass.config.path(
                DIAGNOSTIC_DIRECTORY,
                f"{entry.entry_id}_{MERGED_CATALOG_BASENAME}.yaml",
            )
        )
        snapshot = build_catalog_snapshot(
            catalog,
            host=host,
            port=port,
            local_port=local_port,
            map_path=resolved_map_path,
        )
        await asyncio.to_thread(write_catalog_snapshot, artifact_path, snapshot)
    except (EpsnetError, OSError) as err:
        await client.async_close()
        raise ConfigEntryNotReady(str(err)) from err
    except ConfigEntryNotReady:
        await client.async_close()
        raise

    fast_ms = int(entry.options.get(CONF_FAST_SCAN_INTERVAL, entry.data.get(CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL)) or 0)
    coordinator = EpsnetDataCoordinator(
        hass,
        client=client,
        catalog=catalog,
        name=entry.title,
        scan_interval_milliseconds=int(entry.data[CONF_SCAN_INTERVAL]),
        config_entry=entry,
        fast_scan_interval_milliseconds=fast_ms,
        fast_entries=fast_lane_entries(catalog, _enabled_keys(hass, entry)),
    )
    await coordinator.async_config_entry_first_refresh()
    coordinator.start_fast_lane()
    from .program_watch import ProgramWatcher, read_program_checksum

    # before any entity can write: the names may be from the program before
    # the one that was sent while Home Assistant was off
    checksum = await read_program_checksum(client)
    if checksum is not None:
        coordinator.program_seen(checksum)
    # the names were loaded again, or confirmed to fit the new program
    entry.async_on_unload(entry.add_update_listener(_async_entry_updated))
    _async_register_devices(hass, entry_id=entry.entry_id, catalog=catalog)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = EpsnetRuntimeData(
        catalog=catalog,
        client=client,
        coordinator=coordinator,
        artifact_path=str(artifact_path),
        pub_enrichment_active=bool(entries),
        config_path=str(resolved.path) if resolved.path else None,
        config=config,
    )
    runtime = hass.data[DOMAIN][entry.entry_id]
    await hass.config_entries.async_forward_entry_setups(entry, SUPPORTED_PLATFORMS)
    if resolved.path is not None:
        runtime.sync = ConfigSync(hass, entry, runtime)
        runtime.sync.start()
    from .editor import async_setup_editor

    await async_setup_editor(hass)
    watcher = ProgramWatcher(hass, entry, client, coordinator, catalog)
    entry.async_create_background_task(
        hass, watcher.run(), name=f"{entry.title} - program watch"
    )
    return True


async def _async_entry_updated(hass, entry) -> None:
    """Let the entities see whether the names still fit the PLC's program."""
    runtime = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if runtime is not None:
        runtime.coordinator.async_update_listeners()


# Repairs issues are keyed by entry; HA does not remove them with the entry.
_ENTRY_ISSUE_PREFIXES = (
    "map_changed",
    "modules_not_in_file",
    "no_variable_map",
    "program_changed",
    "unsupported_modules",
)


async def async_remove_entry(hass, entry) -> None:
    """Drop the Repairs issues a deleted entry left behind."""
    from homeassistant.helpers import issue_registry as ir

    from .config_store import async_forget
    from .program_watch import clear_names_issues

    for prefix in _ENTRY_ISSUE_PREFIXES:
        ir.async_delete_issue(hass, DOMAIN, f"{prefix}_{entry.entry_id}")
    clear_names_issues(hass, entry.entry_id)
    await async_forget(hass, entry)
    if not hass.config_entries.async_entries(DOMAIN):
        from .editor import async_remove_editor

        async_remove_editor(hass)


async def async_remove_config_entry_device(hass, config_entry, device_entry) -> bool:
    """Let the user delete a device the PLC no longer gives a reason for.

    A module can change the device it is shown as: when the variable map
    starts or stops naming it, or when its variables turn out to belong to
    another module. The device it was before stays in the registry, empty or
    with entities that are no longer provided; it may be deleted. Devices of
    the current catalog may not.
    """
    runtime = hass.data.get(DOMAIN, {}).get(config_entry.entry_id)
    if runtime is None:
        return False
    current = _registry_identifiers(
        config_entry.entry_id, *runtime.catalog.devices_by_key
    )
    return not (device_entry.identifiers & current)


async def async_unload_entry(hass, entry) -> bool:
    """Unload an EPSNET config entry."""
    runtime = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, SUPPORTED_PLATFORMS
    )
    if unload_ok:
        if runtime is not None:
            if runtime.sync is not None:
                # what was changed in Home Assistant is written before a reload reads it
                await runtime.sync.async_settle()
            await runtime.coordinator.async_shutdown()
            await runtime.client.async_close()
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
