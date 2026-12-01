"""Applying a changed config file: what it will change, then doing it.

The user changes the file and applies it from Configure. First the file is
read and checked as a whole and compared with what runs now; the user sees
how many entities are added, changed, removed and replaced and confirms. Only
then anything changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging

from homeassistant.helpers import device_registry as dr, entity_registry as er

from .config_file import DEFAULT_RULES, ConfigFile, load_config
from .config_edit import update_text
from .config_store import (
    async_read_file,
    async_save_applied,
    async_write_file,
    async_write_pending,
)
from .const import DOMAIN
from .file_catalog import (
    EVENT_KEY_SUFFIX,
    PRESS_KEY_SUFFIX,
    build_file_catalog,
    reconcile_modules,
)
from .models import EntityCatalog

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class ApplyPlan:
    """A file that reads well, and what applying it changes."""

    text: str
    config: ConfigFile
    added: set[str] = field(default_factory=set)
    removed: set[str] = field(default_factory=set)
    # the same input, output or variable as an entity of another kind
    replaced: set[str] = field(default_factory=set)
    changed: set[str] = field(default_factory=set)
    # of the changed ones, those whose shown name changes (their module's or their own)
    renamed: set[str] = field(default_factory=set)
    # of those, the new own name of each whose own name changes
    new_names: dict[str, str] = field(default_factory=dict)
    enable: set[str] = field(default_factory=set)
    disable: set[str] = field(default_factory=set)
    unused_rules: int = 0
    # modules of the PLC put into the file, and modules whose address changed
    new_modules: tuple[str, ...] = ()
    replaced_modules: tuple[tuple[str, str, str], ...] = ()

    @property
    def changes_entities(self) -> bool:
        return bool(self.added or self.removed or self.replaced or self.changed)

    def counts(self) -> dict[str, str]:
        return {
            "added": str(len(self.added)),
            "changed": str(len(self.changed)),
            "removed": str(len(self.removed)),
            "replaced": str(len(self.replaced)),
            "renamed": str(len(self.renamed)),
            "enabled": str(len(self.enable)),
            "disabled": str(len(self.disable)),
            "unused_rules": str(self.unused_rules),
            "new_modules": str(len(self.new_modules)),
            "replaced_modules": ", ".join(
                f"{module} ({old} → {new})" for module, old, new in self.replaced_modules
            )
            or "0",
        }


def enabled_in(config: ConfigFile) -> dict[str, bool]:
    """What the file says outright about entities being enabled, by entity key."""
    from .catalog import PROGRAM_VARIABLE_KEY_PREFIX

    said: dict[str, bool] = {}
    for module in config.modules:
        for key, channel in module.channels.items():
            if channel.enabled is not None:
                said[f"{module.id}_{key}"] = channel.enabled
                said[f"{module.id}_{key}{PRESS_KEY_SUFFIX}"] = channel.enabled
                said[f"{module.id}_{key}{EVENT_KEY_SUFFIX}"] = channel.enabled
    for variable in config.variables:
        if variable.enabled is not None:
            said[PROGRAM_VARIABLE_KEY_PREFIX + variable.name] = variable.enabled
    return said


def _unused_rules(config: ConfigFile) -> int:
    names = [variable.name for variable in config.variables]
    return sum(
        1
        for rule in config.rules
        # the rules every file starts with are no typing mistake
        if rule not in DEFAULT_RULES
        and not any(rule.matches(name) is not None for name in names)
    )


def plan_apply(text: str, applied: ConfigFile, running: EntityCatalog) -> ApplyPlan:
    """What applying ``text`` changes. Raises ConfigFileError when it has errors."""
    config = load_config(text)
    plan = ApplyPlan(text=text, config=config, unused_rules=_unused_rules(config))
    new = build_file_catalog(config, running.runtime_inventory)
    old_specs = {spec.key: spec for spec in running.entities}
    new_specs = {spec.key: spec for spec in new.entities}
    plan.added = new_specs.keys() - old_specs.keys()
    plan.removed = old_specs.keys() - new_specs.keys()
    for key in new_specs.keys() & old_specs.keys():
        before, after = old_specs[key], new_specs[key]
        old_device = running.devices_by_key.get(before.device_key)
        new_device = new.devices_by_key.get(after.device_key)
        device_renamed = (
            old_device is not None and new_device is not None and old_device.name != new_device.name
        )
        if before.platform != after.platform:
            plan.replaced.add(key)
        elif before != after or device_renamed:
            plan.changed.add(key)
            if before.name != after.name or device_renamed:
                plan.renamed.add(key)
            if before.name != after.name:
                plan.new_names[key] = after.name
    # enabled: only what the file says otherwise than the config that runs
    before_said, now_said = enabled_in(applied), enabled_in(config)
    for key, enabled in now_said.items():
        if key in new_specs and key not in plan.added and before_said.get(key) is not enabled:
            (plan.enable if enabled else plan.disable).add(key)
    return plan


async def async_plan(hass, entry, runtime, *, text: str | None = None) -> ApplyPlan | None:
    """The plan for the file as it is now; None when it is what is applied
    and the PLC has no module the file does not know.

    With ``text``, the plan for that text in place of the file's.
    """
    if runtime.sync is not None:
        await runtime.sync.async_settle()
    await async_write_pending(hass, entry)
    read = await async_read_file(hass, entry)
    if read is None:
        return None
    applied_text = read[1]
    if text is None:
        text = read[0]
    modules = reconcile_modules(
        load_config(text),
        runtime.catalog.runtime_inventory.program_layout,
        hass.config.language,
    )
    if modules.added or modules.replaced:
        text = update_text(text, modules.config)
    elif text == applied_text:
        return None
    plan = plan_apply(text, load_config(applied_text), runtime.catalog)
    plan.new_modules, plan.replaced_modules = modules.added, modules.replaced
    return plan


async def async_rename(hass, entry, runtime, new: ConfigFile, *, rename_entity_ids: bool) -> None:
    """Write the names of ``new`` into the file and apply them.

    For a file that is what is applied: with edits waiting in it, they would
    be applied along, unasked.
    """
    text, applied_text = await async_read_file(hass, entry)
    changed = update_text(text, new)
    await async_write_file(hass, entry, changed)
    plan = plan_apply(changed, load_config(applied_text), runtime.catalog)
    await async_apply(hass, entry, plan, rename_entity_ids=rename_entity_ids)


async def async_plan_import(hass, entry, runtime, entries) -> ApplyPlan | None:
    """What taking in freshly loaded variable names would change; None when
    the entry has no config file yet."""
    from .file_catalog import import_map

    read = await async_read_file(hass, entry)
    layout = runtime.catalog.runtime_inventory.program_layout
    if read is None or layout is None or layout.error:
        return None
    applied = load_config(read[1])
    text = update_text(read[1], import_map(applied, layout, tuple(entries)))
    return plan_apply(text, applied, runtime.catalog)


_KEPT = ("area_id", "labels", "hidden_by", "icon")


async def async_apply(hass, entry, plan: ApplyPlan, *, rename_entity_ids: bool) -> None:
    """Make the file what runs: registry changes, then the entry is loaded again."""
    running = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if running is not None and running.sync is not None:
        # from here the registries are changed from the file, not by the user
        await running.sync.async_settle()
        running.sync.paused = True
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    by_key = {
        item.unique_id.removeprefix(prefix): item
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.unique_id.startswith(prefix)
    }
    # an entity the file no longer provides goes: Home Assistant would keep it
    # for good as "no longer provided"
    for key in plan.removed:
        if key in by_key:
            registry.async_remove(by_key[key].entity_id)
    # another kind of entity is a new entity: what the user set on the old
    # one is carried over, its history cannot be
    carried = {}
    for key in plan.replaced:
        if key in by_key:
            carried[key] = {name: getattr(by_key[key], name) for name in _KEPT}
            registry.async_remove(by_key[key].entity_id)
    for keys, disabled_by in (
        (plan.enable, None),
        (plan.disable, er.RegistryEntryDisabler.INTEGRATION),
    ):
        for key in keys:
            item = by_key.get(key)
            if item is not None and item.disabled_by is not disabled_by:
                registry.async_update_entity(item.entity_id, disabled_by=disabled_by)
    # a name typed in Home Assistant is shown instead of the file's: where the
    # file's name changed, the last change is the file's
    for key, name in plan.new_names.items():
        item = by_key.get(key)
        if item is not None and item.name and item.name != name and key not in plan.removed | plan.replaced:
            registry.async_update_entity(item.entity_id, name=name)

    read = await async_read_file(hass, entry)
    if read is not None and read[0] != plan.text:
        # the plan put modules of the PLC into the file
        await async_write_file(hass, entry, plan.text)
    await async_save_applied(hass, entry, plan.text)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    by_key = {
        item.unique_id.removeprefix(prefix): item
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.unique_id.startswith(prefix)
    }
    for key, kept in carried.items():
        if key in by_key:
            registry.async_update_entity(by_key[key].entity_id, **kept)
    if rename_entity_ids:
        for key in sorted(plan.renamed):
            item = by_key.get(key)
            if item is None:
                continue
            wanted = registry.async_regenerate_entity_id(item)
            if wanted != item.entity_id:
                LOGGER.info("Entity ID %s is now %s", item.entity_id, wanted)
                registry.async_update_entity(item.entity_id, new_entity_id=wanted)
    # a module taken out of the file leaves a device without entities
    runtime = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if runtime is None:
        return
    devices = dr.async_get(hass)
    current = {(DOMAIN, f"{prefix}{key}") for key in runtime.catalog.devices_by_key}
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if not device.identifiers & current and not er.async_entries_for_device(
            registry, device.id, include_disabled_entities=True
        ):
            devices.async_remove_device(device.id)
