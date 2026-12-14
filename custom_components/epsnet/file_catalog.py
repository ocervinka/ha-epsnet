"""Devices and entities as the config file says, placed by the PLC program.

The file names the modules, their inputs and outputs and the program's
variables. The PLC program's I/O layout says where each input and output of a
module lies; a module of the file is the one of the same type with the same
address on the bus. Nothing is guessed here: what the file does not say is
the default of the module type.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import re

from .catalog import PROGRAM_VARIABLE_KEY_PREFIX, PROGRAM_VARIABLES_DEVICE_KEY
from .config_file import (
    BINARY_SENSOR_CLASSES,
    BUTTON_CLASS,
    NUMBER_CLASSES,
    SWITCH_CLASSES,
    DEFAULT_PATTERNS,
    DEFAULT_RULES,
    DEFAULT_STRIP,
    ChannelConfig,
    OUTPUT_ROLES,
    ConfigFile,
    ModuleConfig,
    VariableConfig,
    channels_by_key,
    has_front_buttons,
)
from .models import (
    DetectedDevice,
    EntityCatalog,
    EntitySpec,
    MathFormula,
    ModuleChannel,
    PubEntry,
    RuntimeInventory,
    RuntimeModelInfo,
    ValueKind,
    byte_size_for_data_type,
    string_length,
)
from .module_names import channel_name, module_name
from .program_entities import _ROLES, _VALUE_SIZES, _entry_for, _match_items
from .program_layout import ProgramIoLayout
from .runtime_registry import RUNTIME_MODEL_INFOS_BY_CODE
from .variable_values import (
    DATE,
    DATE_TIME,
    DURATION,
    KINDS_BY_DATA_TYPE,
    TEXT,
    TIME_OF_DAY,
)

PRESS_KEY_SUFFIX = "_press"
EVENT_KEY_SUFFIX = "_event"
# a device a rule names for variables; a module's id never has a colon
OWN_DEVICE_KEY_PREFIX = "device:"
_NUMBER_TYPES = frozenset(
    {"BYTE", "USINT", "SINT", "INT", "UINT", "WORD", "DINT", "UDINT", "DWORD", "REAL", "LREAL"}
)
_LAST_ADDRESS = 0xFFFF
_LONGEST_READ = 0xF0
_ACCESS = {"PUB_OUT": "read_only", "PUB_IN": "write_only", "PUB_INOUT": "read_write"}
_PUB_ACCESS = {value: key for key, value in _ACCESS.items()}
_REGISTERS = frozenset("XYRS")
# a TIME variable by the type of entity a rule gives it
_TIME_KINDS = {"number": DURATION, "time": TIME_OF_DAY}
# the unit of a number whose rules give a device class and no unit
_CLASS_UNITS = {
    "temperature": "°C",
    "humidity": "%",
    "moisture": "%",
    "battery": "%",
    "illuminance": "lx",
    "carbon_dioxide": "ppm",
}
# (platform when it can be set, platform when it is only shown)
_KIND_PLATFORMS = {
    DURATION: ("number", "sensor"),
    TIME_OF_DAY: ("time", "sensor"),
    DATE: ("date", "sensor"),
    DATE_TIME: ("datetime", "sensor"),
    TEXT: ("sensor", "sensor"),
}


@dataclass(frozen=True, slots=True)
class PlacedInput:
    """One input or output of a module, where the program puts it."""

    channel: ModuleChannel
    register: str
    storage: str
    data_type: str
    address: int
    bit: int | None
    transform: MathFormula


@dataclass(frozen=True, slots=True)
class PlacedModule:
    """One module of the PLC program with its inputs and outputs."""

    info: RuntimeModelInfo
    cib_address: str | None
    position: str  # "<rack>/<slot>/<line>" in the program
    channels: dict[str, PlacedInput]
    problems: tuple[str, ...] = ()

    @property
    def place(self) -> tuple[str, str]:
        return (self.info.model, self.cib_address or f"@{self.position}")


def place_modules(layout: ProgramIoLayout | None) -> tuple[PlacedModule, ...]:
    """The supported modules of the program, in its order. Empty without a layout."""
    if layout is None or layout.error:
        return ()
    modules: list[PlacedModule] = []
    for master in layout.masters:
        for line in master.devices:
            info = RUNTIME_MODEL_INFOS_BY_CODE.get(line.hw_code or -1)
            if line.kind != "device" or info is None:
                continue
            channels: dict[str, PlacedInput] = {}
            problems = list(line.unsupported)
            for direction, items in (("in", info.inputs), ("out", info.outputs)):
                placed = [i for i in line.items if i.direction == direction]
                if not items:
                    continue
                if any(p.startswith(f"{direction}:") for p in line.unsupported) and not (
                    info.extra_items_ignored and placed
                ):
                    continue
                pairs, problem = _match_items(
                    items, placed, direction, extra_ignored=info.extra_items_ignored
                )
                if problem:
                    problems.append(problem)
                    continue
                for definition, item in pairs:
                    for channel in definition.channels:
                        storage, data_type, address, bit, transform = _entry_for(channel, item)
                        channels[channel.file_key] = PlacedInput(
                            channel, item.zone, storage, data_type, address, bit, transform
                        )
            modules.append(
                PlacedModule(
                    info=info,
                    cib_address=f"{line.serial:04X}" if line.serial is not None else None,
                    position=f"{master.rack}/{master.slot}/{line.line}",
                    channels=channels,
                    problems=tuple(problems),
                )
            )
    return tuple(modules)


def _module_of(module: ModuleConfig) -> tuple[str, str]:
    return (module.type, module.cib_address or f"@{module.position}")


def _slug(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")


# -- the first file --------------------------------------------------------


def _variable_config(entry: PubEntry, **more) -> VariableConfig | None:
    """A variable of the map as the file holds it; None for what cannot be read."""
    data_type = entry.data_type.upper()
    try:
        size = byte_size_for_data_type(data_type, point_name=entry.name)
    except ValueError:
        return None
    if entry.is_virtual or entry.register not in _REGISTERS or entry.access not in _ACCESS:
        return None
    if entry.address < 0 or entry.address + size - 1 > _LAST_ADDRESS:
        return None
    if (data_type == "BOOL") != (entry.bit is not None):
        return None
    return VariableConfig(
        name=entry.name,
        register=entry.register,
        address=entry.address,
        bit=entry.bit,
        data_type=data_type,
        access=_ACCESS[entry.access],
        **more,
    )


def _fits(entry: PubEntry, placed: PlacedInput) -> bool:
    """The variable is of the kind of the input or output at its address."""
    map_type = entry.data_type.upper()
    if (map_type == "BOOL") != (placed.data_type == "BOOL"):
        return False
    return placed.data_type == "BOOL" or (
        _VALUE_SIZES.get(map_type) == _VALUE_SIZES[placed.data_type]
    )


def with_variable_lists(
    config: ConfigFile, layout: ProgramIoLayout | None, entries: tuple[PubEntry, ...]
) -> ConfigFile:
    """``config`` with its three variable lists made from the map again.

    A variable at the address of an input or output of the file is that
    one's (``io``); one an input or output uses stays linked to it, at the
    place the map gives it now; the rest are the others. The entity name and
    the enabled state the file holds for a variable are kept. Variables the
    user defined (``custom``) are not the map's.
    """
    placed_by_place: dict[tuple[str, str], PlacedModule] = {}
    for placed in place_modules(layout):
        placed_by_place.setdefault(placed.place, placed)
    at: dict[tuple[str, int, int | None], tuple[str, PlacedInput]] = {}
    for module in config.modules:
        placed = placed_by_place.get(_module_of(module))
        if placed is None:
            continue
        for key in module.channels:
            item = placed.channels.get(key)
            if item is not None:
                at.setdefault(
                    (item.register, item.address, item.bit), (f"{module.id}/{key}", item)
                )
    before = {v.name: v for v in config.io + config.linked + config.other}
    custom = {v.name for v in config.custom}
    linked_before = {v.name: v for v in config.linked}
    io: list[VariableConfig] = []
    linked: dict[str, VariableConfig] = {}
    other: list[VariableConfig] = []
    seen: set[str] = set()
    for entry in entries:
        if entry.name in seen or entry.name in custom:
            continue
        old = before.get(entry.name)
        kept = (
            {"entity_name": old.entity_name, "enabled": old.enabled} if old is not None else {}
        )
        if entry.name in linked_before:
            old = linked_before[entry.name]
            variable = _variable_config(entry, channel=old.channel, linked_by=old.linked_by)
            if variable is not None:
                linked[entry.name] = variable
                seen.add(entry.name)
            continue
        found = at.get((entry.register, entry.address, entry.bit))
        if found is not None and _fits(entry, found[1]):
            variable = _variable_config(entry, channel=found[0], **kept)
            target = io
        else:
            variable = _variable_config(entry, **kept)
            target = other
        if variable is not None:
            seen.add(entry.name)
            target.append(variable)
    io.sort(key=lambda v: (v.register, v.address, v.bit or 0, v.name))
    other.sort(key=lambda v: (v.name.lower(), v.name))
    return replace(
        config,
        io=tuple(io),
        # one the map no longer has stays as it was: its input or output still names it
        linked=tuple(linked.get(v.name, v) for v in config.linked),
        other=tuple(other),
    )


def first_config(
    layout: ProgramIoLayout | None,
    entries: tuple[PubEntry, ...],
    language: str | None,
) -> ConfigFile:
    """The file a PLC starts with: every module the program places, every
    input and output its type has (also one the program does not use) with a
    generic name in ``language``, and the variables of the map sorted into
    those at an input or output and the rest."""
    taken: set[str] = set()
    modules = [_new_module(placed, taken, language) for placed in place_modules(layout)]
    return import_map(
        ConfigFile(
            modules=tuple(modules),
            strip=DEFAULT_STRIP,
            patterns=DEFAULT_PATTERNS,
            rules=DEFAULT_RULES,
        ),
        layout,
        entries,
    )


# -- the modules of the PLC against those of the file -------------------------


def _new_module(
    placed: PlacedModule, taken: set[str], language: str | None
) -> ModuleConfig:
    slug = _slug(placed.info.model)
    number = 1
    while f"{slug}-{number}" in taken:
        number += 1
    taken.add(f"{slug}-{number}")
    # every input and output the module type has: one the program does not use
    # (a part switched off in the project) waits in the file for when it does
    channels = {}
    for key, channel in channels_by_key(placed.info).items():
        diagnostic = _ROLES[channel.role][3]
        channels[key] = ChannelConfig(
            key=key,
            name=channel_name(channel, language),
            enabled=None if channel.enabled_by_default and not diagnostic else False,
        )
    return ModuleConfig(
        id=f"{slug}-{number}",
        type=placed.info.model,
        name=module_name(placed.info.model, placed.cib_address),
        cib_address=placed.cib_address,
        position=None if placed.cib_address else placed.position,
        channels=channels,
    )


@dataclass(frozen=True, slots=True)
class ModuleChanges:
    config: ConfigFile
    added: tuple[str, ...] = ()  # ids of modules new in the file
    # (id, the address before, the address now) of modules that were replaced
    replaced: tuple[tuple[str, str, str], ...] = ()


def reconcile_modules(
    config: ConfigFile, layout: ProgramIoLayout | None, language: str | None
) -> ModuleChanges:
    """The file's modules brought in line with the modules the PLC program has.

    - A module of the program that the file does not have is added, with
      generic names, as in the first file.
    - A module replaced by another of the same type: the file has one whose
      address the program no longer has, and the program has one of that type
      the file does not know. With exactly one of each for a type, the file's
      module takes the new address; its id, names and entities stay.
    - A module of the file the program does not have stays in the file.
    """
    placed = place_modules(layout)
    if not placed:
        return ModuleChanges(config)
    in_file = {_module_of(module) for module in config.modules}
    in_program = {module.place for module in placed}
    gone: dict[str, list[ModuleConfig]] = {}
    for module in config.modules:
        if _module_of(module) not in in_program and module.cib_address:
            gone.setdefault(module.type, []).append(module)
    new: dict[str, list[PlacedModule]] = {}
    for module in placed:
        if module.place not in in_file:
            new.setdefault(module.info.model, []).append(module)
    new_address: dict[str, str] = {}
    for model, modules in gone.items():
        arrived = new.get(model, [])
        if len(modules) == 1 and len(arrived) == 1 and arrived[0].cib_address:
            new_address[modules[0].id] = arrived[0].cib_address
            new[model] = []
    taken = {module.id for module in config.modules}
    added = [
        _new_module(module, taken, language) for modules in new.values() for module in modules
    ]
    if not new_address and not added:
        return ModuleChanges(config)
    modules = tuple(
        replace(module, cib_address=new_address[module.id])
        if module.id in new_address
        else module
        for module in config.modules
    ) + tuple(added)
    by_id = {module.id: module for module in config.modules}
    return ModuleChanges(
        replace(config, modules=modules),
        added=tuple(module.id for module in added),
        replaced=tuple(
            (module_id, by_id[module_id].cib_address or "", address)
            for module_id, address in new_address.items()
        ),
    )


# -- the import of a variable map --------------------------------------------


def _strip(name: str, prefixes: tuple[str, ...]) -> str:
    for prefix in prefixes:
        if name.startswith(prefix) and len(name) > len(prefix):
            return name[len(prefix) :]
    return name


def _is_command(role: str, variable: VariableConfig, output_role: str) -> bool:
    """A variable can be what the pattern says: a bit to press, or a level to set."""
    if variable.access == "read_only":
        return False
    if role == "level":
        return output_role == "dimmer" and variable.data_type in _NUMBER_TYPES
    return variable.data_type == "BOOL"


def _shared_prefix(names: list[str]) -> str | None:
    """What the names of a module's variables start with, up to an underscore."""
    if len(names) < 2:
        return None
    parts = [name.split("_") for name in names]
    shared = []
    for tokens in zip(*parts):
        if len(set(tokens)) != 1:
            break
        shared.append(tokens[0])
    if not shared or len(shared) == min(len(p) for p in parts):
        shared = shared[:-1]
    return "_".join(shared) or None


def import_map(
    config: ConfigFile,
    layout: ProgramIoLayout | None,
    entries: tuple[PubEntry, ...],
) -> ConfigFile:
    """``config`` after the variable names were loaded (again).

    - the three variable lists are made from the map;
    - each input and output gets ``var``: the name of the variable at its
      address as it is; each module ``var_prefix``: what its variables start
      with (after the ``strip`` prefixes);
    - an output without command variables gets those the patterns find by
      its own name in the map (after the ``strip`` prefixes), exactly;
    - an output that has command variables and no ``control:`` gets
      ``control: commands``. Without the key an output is written directly;

    What a relay or an input is shown as follows the file's rules, by the
    variable written here.

    Never changed: a name, command variables an output already has, a
    ``control:`` that is there.
    """
    config = with_variable_lists(config, layout, entries)
    variable_at = {}
    for variable in config.io:
        if variable.channel is not None:
            variable_at.setdefault(variable.channel, variable)
    other = {variable.name: variable for variable in config.other}
    linked = list(config.linked)
    modules = []
    for module in config.modules:
        roles = {key: channel.role for key, channel in channels_by_key(module.info).items()}
        channels = {}
        stems = []
        for key, channel in module.channels.items():
            variable = variable_at.get(f"{module.id}/{key}")
            # the variable's name as it is, like every other reference to a variable
            var = variable.name if variable is not None else None
            stem = _strip(var, config.strip) if var is not None else None
            if stem is not None:
                stems.append(stem)
            commands = channel.commands
            control = channel.control
            if roles.get(key) in OUTPUT_ROLES:
                if not commands and var is not None:
                    for pattern in config.patterns:
                        found = {}
                        for role, template in pattern.roles.items():
                            candidate = other.get(template.replace("{name}", stem))
                            if candidate is not None and _is_command(role, candidate, roles[key]):
                                found[role] = candidate.name
                        if ("on" in found and "off" in found) or "toggle" in found or "level" in found:
                            commands = found
                            break
                    for name in commands.values():
                        linked.append(
                            replace(
                                other.pop(name),
                                channel=f"{module.id}/{key}",
                                linked_by="pattern",
                                entity_name=None,
                                enabled=None,
                            )
                        )
                if control is None and commands:
                    control = "commands"
            channels[key] = replace(channel, var=var, commands=commands, control=control)
        modules.append(replace(module, var_prefix=_shared_prefix(stems), channels=channels))
    return link_used(
        replace(
            config,
            modules=tuple(modules),
            linked=tuple(linked),
            other=tuple(v for v in config.other if v.name in other),
        )
    )


def link_used(config: ConfigFile) -> ConfigFile:
    """Every variable from ``other`` that an input or output uses moves to ``linked``.

    An output uses its command variables, a button the counters of its
    events. One put there in the file, or before version 2 (when counters
    stayed with the others), is linked by hand.
    """
    other = {variable.name: variable for variable in config.other}
    linked = list(config.linked)
    for module in config.modules:
        for key, channel in module.channels.items():
            names = [*channel.commands.values()] + [
                source.counter for source in channel.events.values() if source.counter
            ]
            for name in names:
                if name in other:
                    linked.append(
                        replace(
                            other.pop(name),
                            channel=f"{module.id}/{key}",
                            linked_by="hand",
                            entity_name=None,
                            enabled=None,
                        )
                    )
    if len(other) == len(config.other):
        return config
    return replace(
        config,
        linked=tuple(linked),
        other=tuple(v for v in config.other if v.name in other),
    )


# -- the two naming actions --------------------------------------------------

_LANGUAGES = ("en", "cs", "sk")


def names_from_program(config: ConfigFile, only: str | None = None) -> ConfigFile:
    """Every module, input and output called as the PLC program calls it,
    without the ``strip`` prefixes (an output's variable is ``state_<name>``).
    An input or output drops what its module is called: Home Assistant shows
    the module's name before it anyway (``HALL_pump`` of ``HALL`` is ``pump``).
    One the program has no name for keeps its name. ``only``: the id of the
    one module to name."""

    def own(module: ModuleConfig, name: str) -> str:
        stem = _strip(name, config.strip)
        prefix = f"{module.var_prefix}_" if module.var_prefix else None
        if prefix and stem.startswith(prefix) and len(stem) > len(prefix):
            return stem[len(prefix) :]
        return stem

    return replace(
        config,
        modules=tuple(
            module
            if only not in (None, module.id)
            else replace(
                module,
                name=module.var_prefix or module.name,
                channels={
                    key: replace(
                        channel,
                        name=own(module, channel.var) if channel.var else channel.name,
                    )
                    for key, channel in module.channels.items()
                },
            )
            for module in config.modules
        ),
    )


def names_generic(
    config: ConfigFile, language: str | None, only: str | None = None
) -> ConfigFile:
    """Every module called by its model and address, every input and output
    by what it is ("Relay 1"), in ``language``. ``only``: the id of the one
    module to name."""
    modules = []
    for module in config.modules:
        if only not in (None, module.id):
            modules.append(module)
            continue
        known = channels_by_key(module.info)
        modules.append(
            replace(
                module,
                name=module_name(module.type, module.cib_address),
                channels={
                    key: replace(channel, name=channel_name(known[key], language))
                    for key, channel in module.channels.items()
                },
            )
        )
    return replace(config, modules=tuple(modules))


@dataclass(frozen=True, slots=True)
class NameChange:
    before: str
    after: str
    # the name that goes is one the user typed: neither generic nor the program's
    typed: bool


def name_changes(old: ConfigFile, new: ConfigFile) -> list[NameChange]:
    """The names that differ between two configs of the same modules."""
    changes: list[NameChange] = []
    for before, after in zip(old.modules, new.modules):
        if before.name != after.name:
            generic = module_name(before.type, before.cib_address)
            changes.append(
                NameChange(
                    before.name, after.name, before.name not in (generic, before.var_prefix)
                )
            )
        known = channels_by_key(before.info)
        for key, channel in before.channels.items():
            renamed = after.channels[key]
            if channel.name == renamed.name:
                continue
            generic_names = {channel_name(known[key], language) for language in _LANGUAGES}
            changes.append(
                NameChange(
                    f"{before.name} {channel.name}",
                    f"{after.name} {renamed.name}",
                    channel.name not in generic_names
                    and channel.name
                    not in (channel.var, _strip(channel.var or "", old.strip)),
                )
            )
    return changes


# -- entities from the file ------------------------------------------------


def _storage(data_type: str) -> str:
    if data_type == "BOOL":
        return "B"
    if data_type in ("REAL", "LREAL"):
        return "F"
    return {1: "B", 2: "W", 4: "L"}.get(_VALUE_SIZES.get(data_type, 0), "B")


def _variable_entry(variable: VariableConfig) -> PubEntry:
    return PubEntry(
        name=variable.name,
        register=variable.register,
        storage=_storage(variable.data_type),
        address=variable.address,
        bit=variable.bit,
        data_type=variable.data_type,
        access=_PUB_ACCESS[variable.access],
        line_number=0,
    )


def _value_kind(data_type: str) -> ValueKind:
    if data_type == "BOOL":
        return ValueKind.BOOL
    return ValueKind.FLOAT if data_type == "REAL" else ValueKind.INT


class _Builder:
    def __init__(self, config: ConfigFile, inventory: RuntimeInventory) -> None:
        self.config = config
        self.inventory = inventory
        self.entries: dict[str, PubEntry] = {v.name: _variable_entry(v) for v in config.variables}
        self.devices: dict[str, DetectedDevice] = {}
        self.specs: list[EntitySpec] = []
        self.report: list[dict[str, object]] = []
        # variables an input or output uses: they get no entity of their own
        self.used: set[str] = {v.name for v in config.linked}
        # variables shown on a module's device
        self.device_of: dict[str, str] = {}

    def add_module(self, module: ModuleConfig, placed: PlacedModule | None) -> None:
        info = module.info
        self.devices[module.id] = DetectedDevice(
            key=module.id,
            name=module.name,
            type_key=info.type_key,
            model=info.model,
            subsystem=info.subsystem,
            manufacturer=info.manufacturer,
            unit_code=info.unit_code,
        )
        report: dict[str, object] = {
            "id": module.id,
            "model": info.model,
            "cib_address": module.cib_address,
            "position": placed.position if placed else module.position,
            "problems": list(placed.problems) if placed else ["not in the PLC program"],
            "channels": 0,
            # inputs and outputs of the file that the program does not use
            "not_used": [],
        }
        self.report.append(report)
        if placed is None:
            return
        front_buttons = (
            [key for key, c in placed.channels.items() if c.channel.role == "local_switch"]
            if has_front_buttons(info)
            else []
        )
        outputs = [
            key for key, c in placed.channels.items() if c.channel.role in ("relay", "dimmer")
        ]
        front_button_of = (
            dict(zip(outputs, front_buttons)) if len(outputs) == len(front_buttons) else {}
        )
        for key, channel in module.channels.items():
            for name in channel.variables:
                self.device_of[name] = module.id
            self.used.update(channel.commands.values())
            self.used.update(s.counter for s in channel.events.values() if s.counter)
            item = placed.channels.get(key)
            if item is None:
                report["not_used"].append(key)
                continue
            self._add_channel(module, channel, item, placed, front_button_of.get(key))
            report["channels"] = int(report["channels"]) + 1

    def _entry(self, name: str, item: PlacedInput, *, writable: bool = False) -> None:
        self.entries[name] = PubEntry(
            name=name,
            register=item.register,
            storage=item.storage,
            address=item.address,
            bit=item.bit,
            data_type=item.data_type,
            access="PUB_INOUT" if writable else "PUB_OUT",
            line_number=0,
            is_virtual=True,
        )

    def _add_channel(
        self,
        module: ModuleConfig,
        channel: ChannelConfig,
        item: PlacedInput,
        placed: PlacedModule,
        front_button: str | None,
    ) -> None:
        role = item.channel.role
        platform, device_class, unit, diagnostic = _ROLES[role]
        key = f"{module.id}_{channel.key}"
        enabled = (
            channel.enabled
            if channel.enabled is not None
            else item.channel.enabled_by_default and not diagnostic
        )
        self._entry(key, item)
        spec = EntitySpec(
            key=key,
            platform=platform,
            name=channel.name,
            state_name=key,
            value_kind=_value_kind(item.data_type),
            device_class=device_class,
            native_unit_of_measurement=unit,
            enabled_by_default=enabled,
            device_key=module.id,
            transform_read=item.transform,
            diagnostic=diagnostic,
            from_program=True,
        )
        changes: dict[str, object] = {}
        ha_type, device_class = self.config.shown(channel, role)
        if role == "input":
            changes = {
                # a push button is a class of its presses, not of the input
                "device_class": None if device_class == BUTTON_CLASS else device_class,
                "inverted": channel.inverted,
            }
        elif role == "button":
            changes = {"device_class": None}
            if placed.info.buttons_pressable:
                self._add_press(module, channel, item, enabled)
        if channel.events:
            self._add_events(module, channel, key, enabled)
        elif role in ("relay", "led", "dimmer"):
            changes = self._output(module, channel, placed, front_button)
            if role == "relay":
                changes |= {
                    "platform": "light" if ha_type == "light" else "switch",
                    "device_class": device_class,
                }
            elif role == "led":
                changes |= {"platform": "switch", "device_class": None}
            else:
                changes |= {
                    "platform": "light",
                    "native_unit_of_measurement": None,
                    "supports_brightness": True,
                    "brightness_scale": 100.0,
                }
        self.specs.append(_replace(spec, changes))

    def _add_events(
        self, module: ModuleConfig, channel: ChannelConfig, state_name: str, enabled: bool
    ) -> None:
        """The event entity of a button: the presses the file switches on."""
        self.specs.append(
            EntitySpec(
                key=f"{state_name}{EVENT_KEY_SUFFIX}",
                platform="event",
                name=f"{channel.name} presses",
                state_name=state_name,
                value_kind=ValueKind.BOOL,
                enabled_by_default=enabled,
                device_key=module.id,
                from_program=True,
                events=tuple(
                    (event, source.method, source.counter)
                    for event, source in channel.events.items()
                ),
                name_of=channel.name,
            )
        )

    def _add_press(
        self, module: ModuleConfig, channel: ChannelConfig, item: PlacedInput, enabled: bool
    ) -> None:
        name = f"{module.id}_{channel.key}{PRESS_KEY_SUFFIX}"
        self._entry(name, item, writable=True)
        self.specs.append(
            EntitySpec(
                key=name,
                platform="button",
                name=f"{channel.name} press",
                state_name=name,
                value_kind=ValueKind.BOOL,
                enabled_by_default=enabled,
                device_key=module.id,
                from_program=True,
                press_name=name,
                press_of=channel.name,
            )
        )

    def _output(
        self,
        module: ModuleConfig,
        channel: ChannelConfig,
        placed: PlacedModule,
        front_button: str | None,
    ) -> dict[str, object]:
        """How the output is controlled (the file's ``control:``)."""
        control = channel.control or ("commands" if channel.commands else "direct")
        if control == "direct":
            return {"direct_output": True}
        if control == "front_button" and front_button is not None:
            button = placed.channels[front_button]
            name = f"{module.id}_{front_button}{PRESS_KEY_SUFFIX}"
            self._entry(name, button, writable=True)
            return {"direct_output": True, "press_name": name}
        if control == "commands":
            return {
                "on_command_name": channel.commands.get("on"),
                "off_command_name": channel.commands.get("off"),
                "toggle_command_name": channel.commands.get("toggle"),
                "set_value_name": channel.commands.get("level"),
            }
        # never: the entity only shows the state
        return {}

    def add_variables(self) -> None:
        for variable in sorted(
            self.config.custom + self.config.io + self.config.other,
            key=lambda v: (v.name.lower(), v.name),
        ):
            if variable.name in self.used or variable.channel is not None:
                continue
            spec = self._variable_spec(variable)
            if spec is not None:
                self.specs.append(spec)

    def _variable_spec(self, variable: VariableConfig) -> EntitySpec | None:
        # applied_settings() below tells the page which of the rules' settings
        # this takes: keep the two in step
        data_type = variable.data_type
        if variable.access == "write_only":
            return None  # cannot be read: nothing to show
        text_length = string_length(data_type)
        kinds = KINDS_BY_DATA_TYPE.get(data_type, ())
        if text_length is not None:
            kinds = (TEXT,) if text_length < _LONGEST_READ else ()
        is_bool = data_type == "BOOL"
        is_number = data_type in _NUMBER_TYPES
        if not is_bool and not kinds and not is_number:
            return None
        properties = self.config.rule_properties(variable.name)
        writable = (
            variable.access == "read_write"
            and variable.register == "R"
            and properties.get("access") != "read_only"
        )
        entry = self.entries[variable.name]
        # a rule's code page, else the one of the file's settings; "auto" is
        # UTF-8 when the bytes are valid UTF-8, else Windows-1250
        encoding = properties.get("text_encoding") or self.config.text_encoding
        if text_length is not None and encoding != "auto":
            entry = self.entries[variable.name] = replace(entry, text_encoding=str(encoding))
        kind = None
        number: dict[str, object] = {}
        # the device class a rule gives, where the entity has such a class
        wanted_class = properties.get("device_class")
        device_class = None
        if kinds:
            wanted = _TIME_KINDS.get(str(properties.get("ha_type")))
            kind = wanted if wanted in kinds else kinds[0]
            settable, shown = _KIND_PLATFORMS[kind]
            can_set = writable and kind != TEXT
            platform = settable if can_set else shown
        elif is_bool:
            can_set = writable
            platform = "switch" if writable else "binary_sensor"
            if wanted_class in (SWITCH_CLASSES if writable else BINARY_SENSOR_CLASSES):
                device_class = wanted_class
        else:
            can_set = writable
            choices = properties.get("choices") if data_type not in ("REAL", "LREAL") else None
            if choices:
                platform = "select" if writable else "sensor"
                number = {"choices": tuple(choices.items())}
            else:
                platform = "number" if writable else "sensor"
                if wanted_class in NUMBER_CLASSES:
                    device_class = wanted_class
                number = {
                    "native_unit_of_measurement": properties.get("unit")
                    or _CLASS_UNITS.get(device_class or ""),
                    "scale": properties.get("scale"),
                    "precision": properties.get("precision"),
                    "min_value": properties.get("min"),
                    "max_value": properties.get("max"),
                    "no_value": tuple(properties.get("no_value", ())),
                }
        device_key = self.device_of.get(variable.name)
        if device_key is None and properties.get("device"):
            device_key = self._own_device(str(properties["device"]))
        return EntitySpec(
            key=PROGRAM_VARIABLE_KEY_PREFIX + variable.name,
            platform=platform,
            name=variable.entity_name or variable.name,
            state_name=variable.name,
            value_kind=entry.value_kind,
            set_value_name=variable.name if can_set else None,
            enabled_by_default=bool(variable.enabled),
            device_key=device_key or PROGRAM_VARIABLES_DEVICE_KEY,
            variable=True,
            variable_kind=kind,
            device_class=device_class,
            fast=bool(properties.get("fast")),
            end_of_day=bool(properties.get("end_of_day")) and kind == TIME_OF_DAY,
            **number,
        )

    def _own_device(self, name: str) -> str:
        """A device of the user's own, made by a rule that names it."""
        key = f"{OWN_DEVICE_KEY_PREFIX}{_slug(name)}"
        if key not in self.devices:
            self.devices[key] = DetectedDevice(
                key=key,
                name=name,
                type_key="variables",
                model="",
                subsystem="plc",
                manufacturer="",
                )
        return key


def _replace(spec: EntitySpec, changes: dict[str, object]) -> EntitySpec:
    return replace(spec, **changes) if changes else spec


def build_file_catalog(config: ConfigFile, inventory: RuntimeInventory) -> EntityCatalog:
    """The devices and entities the config file gives on this PLC."""
    placed_by_place: dict[tuple[str, str], PlacedModule] = {}
    for placed in place_modules(inventory.program_layout):
        placed_by_place.setdefault(placed.place, placed)
    builder = _Builder(config, inventory)
    for module in config.modules:
        builder.add_module(module, placed_by_place.get(_module_of(module)))
    builder.add_variables()
    if any(spec.device_key == PROGRAM_VARIABLES_DEVICE_KEY for spec in builder.specs):
        model = (inventory.controller_identity or "").split(" ", 1)[0] or "PLC"
        builder.devices[PROGRAM_VARIABLES_DEVICE_KEY] = DetectedDevice(
            key=PROGRAM_VARIABLES_DEVICE_KEY,
            name=model,
            type_key="plc",
            model=model,
            subsystem="plc",
        )
    entities = tuple(builder.specs)
    keys_by_device: dict[str, list[str]] = {}
    for spec in entities:
        keys_by_device.setdefault(spec.device_key, []).append(spec.key)
    devices = {
        key: replace(device, entity_keys=tuple(sorted(keys_by_device.get(key, ()))))
        for key, device in builder.devices.items()
    }
    supported = tuple(
        d for d in inventory.devices if d.runtime_type_code in RUNTIME_MODEL_INFOS_BY_CODE
    )
    return EntityCatalog(
        entries_by_name=builder.entries,
        devices_by_key=devices,
        entities=entities,
        # what is read: every entity's state, and the counters of button events
        state_names=tuple(
            dict.fromkeys(
                name
                for spec in entities
                for name in (spec.state_name, *(c for _e, _m, c in spec.events if c))
            )
        ),
        runtime_inventory=replace(inventory, devices=supported),
        unsupported_runtime_devices=tuple(
            d for d in inventory.devices if d.runtime_type_code not in RUNTIME_MODEL_INFOS_BY_CODE
        ),
        program_report=tuple(builder.report),
        # variables of the map that belong to an input or output of a module
        channels_named_by_map=sum(v.channel is not None for v in config.io)
        + len(config.linked),
    )


def applied_settings(variable: VariableConfig, properties: dict[str, object]) -> dict[str, object]:
    """Which of the rules' settings the entity of a program variable takes,
    by the variable's type; the type of entity, class, unit and access apart."""
    data_type = variable.data_type
    kinds = KINDS_BY_DATA_TYPE.get(data_type, ())
    if string_length(data_type) is not None:
        keys: tuple[str, ...] = ("text_encoding",)
    elif kinds:
        wanted = _TIME_KINDS.get(str(properties.get("ha_type")))
        keys = ("end_of_day",) if (wanted if wanted in kinds else kinds[0]) == TIME_OF_DAY else ()
    elif data_type == "BOOL" or data_type not in _NUMBER_TYPES:
        keys = ()
    elif properties.get("choices") and data_type not in ("REAL", "LREAL"):
        keys = ("choices",)
    else:
        keys = ("scale", "precision", "min", "max", "no_value")
    found: dict[str, object] = {}
    for key in (*keys, "device", "fast"):
        value = properties.get(key)
        if value is None or value is False or value == () or value == []:
            continue
        if key == "choices":
            value = {str(number): text for number, text in dict(value).items()}
        elif key == "no_value":
            value = list(value)
        found[key] = value
    return found
