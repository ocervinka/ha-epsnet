"""The config file follows what the user changes in Home Assistant.

For names and for ``enabled`` the last change wins, wherever it was made: the
file's value reaches Home Assistant when the file is applied, and a change
made in Home Assistant is written into the file at once.

- An entity enabled or disabled in Home Assistant: ``enabled:`` of its input,
  output or variable.
- A name typed in the entity's dialog: ``name:``. It also stays in Home
  Assistant, which shows a name typed there as it is, without the module's
  name before it. When the file's name changes later, applying the file puts
  the new name there too.
- A name typed for a module's device: the module's ``name:``. The integration
  takes it as its own name for the device and clears Home Assistant's override.

What was changed while the integration was not running is found at its next
start: the registry is compared with the config that is applied.

The entity that writes a press and a button's events entity have no keys of
their own in the file; what the user sets on them stays in Home Assistant.
"""

from __future__ import annotations

import asyncio
import logging

from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .config_edit import Change, apply_changes, target_of
from .config_file import ConfigFile
from .config_store import async_record_changes
from .const import DOMAIN
from .file_catalog import build_file_catalog
from .models import EntityCatalog

LOGGER = logging.getLogger(__name__)

# disabled with its device or its config entry: not said about this entity
_NOT_ABOUT_THE_ENTITY = (
    er.RegistryEntryDisabler.DEVICE,
    er.RegistryEntryDisabler.CONFIG_ENTRY,
    er.RegistryEntryDisabler.HASS,
)


def _entity_changes(
    config: ConfigFile, enabled_now: bool | None, item: er.RegistryEntry, key: str,
    *, name: bool, enabled: bool,
) -> list[Change]:
    """What the registry says otherwise than the config about one entity."""
    target = target_of(config, key)
    if target is None:
        return []
    changes = []
    if name and item.name and item.name.strip() and item.name.strip() != _name_in(config, target):
        changes.append(Change(*target, "name", item.name.strip()))
    if (
        enabled
        and enabled_now is not None
        and item.disabled_by not in _NOT_ABOUT_THE_ENTITY
        and (item.disabled_by is None) is not enabled_now
    ):
        changes.append(Change(*target, "enabled", item.disabled_by is None))
    return changes


def _name_in(config: ConfigFile, target: tuple[str | None, str]) -> str | None:
    """The name the config has for an input, an output or a variable."""
    module_id, key = target
    if module_id is None:
        return next((v.entity_name for v in config.variables if v.name == key), None)
    for module in config.modules:
        if module.id == module_id:
            return module.channels[key].name
    return None


def _module_of(config: ConfigFile, entry_id: str, device: dr.DeviceEntry) -> str | None:
    modules = {module.id for module in config.modules}
    for domain, identifier in device.identifiers:
        key = identifier.removeprefix(f"{entry_id}_")
        if domain == DOMAIN and key in modules:
            return key
    return None


@callback
def async_catch_up(hass, entry, config: ConfigFile, catalog: EntityCatalog) -> list[Change]:
    """What was changed in Home Assistant while the integration was not running.

    A name typed for an entity stays there as well; a device's is taken (its
    override is cleared). The caller writes the changes into the config.
    """
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    enabled_now = {spec.key: spec.enabled_by_default for spec in catalog.entities}
    changes: list[Change] = []
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if not item.unique_id.startswith(prefix):
            continue
        key = item.unique_id.removeprefix(prefix)
        changes.extend(
            _entity_changes(config, enabled_now.get(key), item, key, name=True, enabled=True)
        )
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        module = _module_of(config, entry.entry_id, device)
        if module is not None and device.name_by_user and device.name_by_user.strip():
            name = device.name_by_user.strip()
            changes.append(Change(module, None, "name", name))
            devices.async_update_device(device.id, name=name, name_by_user=None)
    if changes:
        LOGGER.info(
            "%s: %d change(s) made in Home Assistant while the integration was not "
            "running are written into the config file",
            entry.title,
            len(changes),
        )
    return changes


class ConfigSync:
    """Listens to the registries while the entry is loaded."""

    def __init__(self, hass, entry, runtime) -> None:
        self.hass = hass
        self.entry = entry
        self.runtime = runtime
        # an apply changes the registries itself, from the file
        self.paused = False
        self._lock = asyncio.Lock()
        self._waiting: list[Change] = []

    def start(self) -> None:
        self.entry.async_on_unload(
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._entity_changed)
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, self._device_changed)
        )

    async def async_settle(self) -> None:
        """Wait until what was changed so far is written."""
        async with self._lock:
            await self._async_write()

    @callback
    def _entity_changed(self, event) -> None:
        if self.paused or event.data["action"] != "update":
            return
        happened = event.data.get("changes", {})
        if "name" not in happened and "disabled_by" not in happened:
            return
        registry = er.async_get(self.hass)
        item = registry.async_get(event.data["entity_id"])
        prefix = f"{self.entry.entry_id}_"
        if (
            item is None
            or item.config_entry_id != self.entry.entry_id
            or not item.unique_id.startswith(prefix)
        ):
            return
        key = item.unique_id.removeprefix(prefix)
        enabled_now = next(
            (s.enabled_by_default for s in self.runtime.catalog.entities if s.key == key), None
        )
        changes = _entity_changes(
            self.runtime.config, enabled_now, item, key,
            name="name" in happened, enabled="disabled_by" in happened,
        )
        if not changes:
            return
        self._take(changes)

    @callback
    def _device_changed(self, event) -> None:
        if (
            self.paused
            or event.data["action"] != "update"
            or "name_by_user" not in event.data.get("changes", {})
        ):
            return
        devices = dr.async_get(self.hass)
        device = devices.async_get(event.data["device_id"])
        if device is None or self.entry.entry_id not in device.config_entries:
            return
        module = _module_of(self.runtime.config, self.entry.entry_id, device)
        if module is None or not device.name_by_user or not device.name_by_user.strip():
            return
        name = device.name_by_user.strip()
        self._take([Change(module, None, "name", name)])
        devices.async_update_device(device.id, name=name, name_by_user=None)

    @callback
    def _take(self, changes: list[Change]) -> None:
        """The running entities show the change; the config is written after."""
        runtime = self.runtime
        runtime.config = apply_changes(runtime.config, changes)
        catalog = build_file_catalog(runtime.config, runtime.catalog.runtime_inventory)
        runtime.catalog = runtime.coordinator.catalog = catalog
        specs = {spec.key: spec for spec in catalog.entities}
        registry = er.async_get(self.hass)
        for key, entity in list(runtime.coordinator.entities_by_key.items()):
            spec = specs.get(key)
            if spec is None or spec == entity.spec:
                continue
            entity.take_spec(spec)
            item = registry.async_get(entity.entity_id)
            name = entity.name
            if item is not None and isinstance(name, str) and item.original_name != name:
                # the entity that writes a press is named after its button
                registry.async_update_entity(entity.entity_id, original_name=name)
            entity.async_write_ha_state()
        self._waiting.extend(changes)
        self.hass.async_create_task(self.async_settle(), eager_start=False)

    async def _async_write(self) -> None:
        changes, self._waiting = self._waiting, []
        if not changes:
            return
        try:
            await async_record_changes(self.hass, self.entry, changes)
        except Exception:  # noqa: BLE001 - the change stays in Home Assistant
            LOGGER.exception(
                "%s: a change made in Home Assistant could not be written into the config",
                self.entry.title,
            )
