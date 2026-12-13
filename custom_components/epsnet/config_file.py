"""The config file: one YAML file per PLC that says how it is shown in Home Assistant.

It lists every module with its inputs and outputs, and the program's
variables. The integration writes the first version; afterwards it does only
what the file says. This module is the format: the data it holds, a reader
that checks a whole file and reports every problem with its line, and a
writer. Nothing here talks to the PLC or to Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import codecs
import re

import yaml

from .models import ModuleChannel, RuntimeModelInfo, byte_size_for_data_type
from .runtime_registry import RUNTIME_MODEL_INFOS_BY_CODE

VERSION = 3

# The variable lists under ``variables:``, in the order the file has them.
LIST_KEYS = ("custom", "io", "linked", "other")

# What version 1 of the file called things; ``migrate_text`` renames them.
_VERSION_1_LISTS = {"own": "custom", "inputs_outputs": "io", "attached": "linked", "free": "other"}
_VERSION_1_VARIABLES_KEYS = {**_VERSION_1_LISTS, "attach": "find_commands"}
_VERSION_1_VARIABLE_KEYS = {"used_by": "channel", "by": "linked_by"}
# What version 2 had under ``as:``: these were types of entity, the others
# device classes, of which one had a name of its own.
_VERSION_2_HA_TYPES = {"switch": "switch", "light": "light", "duration": "number", "time_of_day": "time"}
_VERSION_2_DEVICE_CLASSES = {"contact": "opening"}

# the parser written in C where PyYAML has it: a file of a whole house is
# several thousand lines, and the Python one takes most of a second for it
_BaseLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _keys(node: yaml.Node | None) -> list[tuple[str, yaml.Node, yaml.Node]]:
    """(key, its node, its value's node) for every plain key of a mapping."""
    if not isinstance(node, yaml.MappingNode):
        return []
    return [(key.value, key, value) for key, value in node.value if isinstance(key, yaml.ScalarNode)]


def _items(node: yaml.Node | None) -> list[yaml.Node]:
    return node.value if isinstance(node, yaml.SequenceNode) else []


def _root_of(text: str, version: str) -> tuple[dict[str, yaml.Node], yaml.Node] | None:
    """The top keys of a file of ``version`` and the node of its number; else None."""
    if re.search(rf"^version\s*:\s*{version}\s*(#.*)?$", text, re.MULTILINE) is None:
        return None
    try:
        root = yaml.compose(text, Loader=_BaseLoader)
    except yaml.YAMLError:
        return None  # the reader says what is wrong with it
    top = {name: value for name, _, value in _keys(root)}
    number = top.get("version")
    if not isinstance(number, yaml.ScalarNode) or number.value != version:
        return None
    return top, number


def _rewritten(text: str, changes: list[tuple[yaml.Node, str, str]]) -> str:
    """``text`` with each node's old text replaced by the new one, in place."""
    lines = text.split("\n")
    # from the end of a line, so that what is before on it keeps its column
    changes.sort(key=lambda c: (c[0].start_mark.line, c[0].start_mark.column), reverse=True)
    for node, old, new in changes:
        start, end = node.start_mark, node.end_mark
        if start.line != end.line or start.line >= len(lines):
            continue
        line = lines[start.line]
        written = line[start.column : end.column]
        if old in written:  # else it stays, and the reader names the line
            lines[start.line] = line[: start.column] + written.replace(old, new, 1) + line[end.column :]
    return "\n".join(lines)


def _version_1_to_2(text: str) -> str:
    """Version 2 renamed the lists under ``variables:`` (``own``,
    ``inputs_outputs``, ``attached``, ``free``) and ``attach`` there, a
    variable's ``used_by`` and ``by``, the ``program_name`` of a module and of
    an input or output, and a rule's ``access: never_write``."""
    found = _root_of(text, "1")
    if found is None:
        return text
    top, version = found
    changes: list[tuple[yaml.Node, str, str]] = [(version, "1", "2")]  # (node, its text, the new one)

    def rename(node: yaml.Node | None, names: dict[str, str]) -> None:
        changes.extend((key, name, names[name]) for name, key, _ in _keys(node) if name in names)

    for module in _items(top.get("modules")):
        rename(module, {"program_name": "var_prefix"})
        channels = {name: value for name, _, value in _keys(module)}.get("channels")
        for _, _, channel in _keys(channels):
            rename(channel, {"program_name": "var"})
    variables = top.get("variables")
    rename(variables, _VERSION_1_VARIABLES_KEYS)
    for name, _, items in _keys(variables):
        for item in _items(items):
            if name == "rules":
                changes.extend(
                    (value, "never_write", "read_only")
                    for key, _, value in _keys(item)
                    if key == "access"
                    and isinstance(value, yaml.ScalarNode)
                    and value.value == "never_write"
                )
            elif name in _VERSION_1_LISTS or name in LIST_KEYS:
                rename(item, _VERSION_1_VARIABLE_KEYS)
    return _rewritten(text, changes)


def _version_2_to_3(text: str) -> str:
    """Version 3 says what a thing is in Home Assistant's own words: ``as:``
    became ``ha_type:`` (the type of entity) or ``device_class:``."""
    found = _root_of(text, "2")
    if found is None:
        return text
    top, version = found
    changes: list[tuple[yaml.Node, str, str]] = [(version, "2", "3")]

    def rename(node: yaml.Node | None) -> None:
        for name, key, value in _keys(node):
            if name != "as" or not isinstance(value, yaml.ScalarNode):
                continue
            ha_type = _VERSION_2_HA_TYPES.get(value.value)
            if ha_type is not None:
                changes.append((key, "as", "ha_type"))
                if ha_type != value.value:
                    changes.append((value, value.value, ha_type))
            else:
                changes.append((key, "as", "device_class"))
                if value.value in _VERSION_2_DEVICE_CLASSES:
                    changes.append((value, value.value, _VERSION_2_DEVICE_CLASSES[value.value]))

    for module in _items(top.get("modules")):
        channels = {name: value for name, _, value in _keys(module)}.get("channels")
        for _, _, channel in _keys(channels):
            rename(channel)
    variables = {name: value for name, _, value in _keys(top.get("variables"))}
    for rule in _items(variables.get("rules")):
        rename(rule)
    return _rewritten(text, changes)


def migrate_text(text: str) -> str:
    """A file of an earlier version as this one: the same text with the renamed words.

    Only those words change: comments and everything else stay, and every
    line keeps its number. Any other text, and one that is not YAML, is
    returned as it is.
    """
    return _version_2_to_3(_version_1_to_2(text))


MODEL_INFOS_BY_TYPE: dict[str, RuntimeModelInfo] = {
    info.model: info for info in RUNTIME_MODEL_INFOS_BY_CODE.values()
}

# What a thing is in Home Assistant is said in Home Assistant's own words:
# ``ha_type:`` is the type of entity where there is a choice, ``device_class:``
# the device class of that entity. The classes are listed here, not taken
# from Home Assistant, so that this module needs none of it; a test compares.
BINARY_SENSOR_CLASSES = (
    "battery", "battery_charging", "carbon_monoxide", "cold", "connectivity", "door",
    "garage_door", "gas", "heat", "light", "lock", "moisture", "motion", "moving",
    "occupancy", "opening", "plug", "power", "presence", "problem", "running", "safety",
    "smoke", "sound", "tamper", "update", "vibration", "window",
)
# of a sensor that shows a number, and of a number that can be set
NUMBER_CLASSES = (
    "absolute_humidity", "apparent_power", "aqi", "area", "atmospheric_pressure", "battery",
    "blood_glucose_concentration", "carbon_dioxide", "carbon_monoxide", "conductivity",
    "current", "data_rate", "data_size", "distance", "duration", "energy", "energy_distance",
    "energy_storage", "frequency", "gas", "humidity", "illuminance", "irradiance", "moisture",
    "monetary", "nitrogen_dioxide", "nitrogen_monoxide", "nitrous_oxide", "ozone", "ph", "pm1",
    "pm10", "pm25", "pm4", "power", "power_factor", "precipitation", "precipitation_intensity",
    "pressure", "reactive_energy", "reactive_power", "signal_strength", "sound_pressure",
    "speed", "sulphur_dioxide", "temperature", "temperature_delta",
    "volatile_organic_compounds", "volatile_organic_compounds_parts", "voltage", "volume",
    "volume_flow_rate", "volume_storage", "water", "weight", "wind_direction", "wind_speed",
)
SWITCH_CLASSES = ("outlet", "switch")
# an input that is a push button: the class of the entity that tells its presses
BUTTON_CLASS = "button"

# By the role a module type gives an input or output. The first type of
# entity is what an absent key means.
HA_TYPES_BY_ROLE = {"relay": ("switch", "light")}
DEVICE_CLASSES_BY_ROLE = {
    "relay": SWITCH_CLASSES,
    "input": (BUTTON_CLASS,) + BINARY_SENSOR_CLASSES,
    "button": (BUTTON_CLASS,),
}
# a TIME variable: a duration in seconds, or a time of day
HA_TYPES_FOR_TIME = ("number", "time")
# what a rule can say; each acts where it fits
HA_TYPES_IN_RULES = HA_TYPES_BY_ROLE["relay"] + HA_TYPES_FOR_TIME
DEVICE_CLASSES_IN_RULES = tuple(
    sorted({BUTTON_CLASS, *BINARY_SENSOR_CLASSES, *NUMBER_CLASSES, *SWITCH_CLASSES})
)
OUTPUT_ROLES = frozenset({"relay", "dimmer", "led"})
CONTROLS = ("commands", "direct", "front_button", "never")
COMMAND_ROLES = ("on", "off", "toggle", "level")
EVENTS = ("single", "double", "long")
LINKED_BY = ("pattern", "hand")
ACCESS = ("read_write", "read_only", "write_only")

_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_CIB_RE = re.compile(r"^[0-9A-Fa-f]{4}$")
_POSITION_RE = re.compile(r"^\d+/\d+/\d+$")
_ADDRESS_RE = re.compile(r"^([XYRS])\s*(\d+)(?:\.([0-7]))?$")
_CHANNEL_RE = re.compile(r"^([^/\s]+)/([^/\s]+)$")
_RULE_WORD_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}|\*")


@dataclass(frozen=True, slots=True)
class Problem:
    """One thing wrong with a file, and the line it is on."""

    line: int
    message: str

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}"


class ConfigFileError(ValueError):
    """The file cannot be used; ``problems`` lists everything found."""

    def __init__(self, problems: list[Problem]) -> None:
        self.problems = tuple(sorted(problems, key=lambda p: p.line))
        super().__init__("; ".join(str(p) for p in self.problems))


@dataclass(frozen=True, slots=True)
class EventSource:
    """How one kind of press of a button is noticed."""

    method: str  # "scan" or "counter"
    counter: str | None = None


@dataclass(frozen=True, slots=True)
class ChannelConfig:
    """One input, output or measured value of a module."""

    key: str
    name: str
    var: str | None = None  # the variable the PLC program has at it
    enabled: bool | None = None  # None: the module type's default
    ha_type: str | None = None  # the type of entity, where there is a choice
    device_class: str | None = None  # Home Assistant's device class
    inverted: bool = False
    events: dict[str, EventSource] = field(default_factory=dict)
    control: str | None = None
    commands: dict[str, str] = field(default_factory=dict)
    variables: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ModuleConfig:
    id: str
    type: str
    name: str
    cib_address: str | None = None
    position: str | None = None
    var_prefix: str | None = None  # what the names of its variables start with
    channels: dict[str, ChannelConfig] = field(default_factory=dict)

    @property
    def info(self) -> RuntimeModelInfo:
        return MODEL_INFOS_BY_TYPE[self.type]


@dataclass(frozen=True, slots=True)
class VariableConfig:
    """One variable of the PLC program: where it is and what it holds."""

    name: str  # the variable's name in the PLC program: the file's ``var:``
    register: str
    address: int
    bit: int | None
    data_type: str
    access: str = "read_write"
    channel: str | None = None  # the input or output it is of: "<module id>/<its key>"
    linked_by: str | None = None  # how it got linked: "pattern" or "hand"
    entity_name: str | None = None  # the name shown: the file's ``name:``
    enabled: bool | None = None

    @property
    def address_text(self) -> str:
        bit = f".{self.bit}" if self.bit is not None else ""
        return f"{self.register} {self.address}{bit}"


# What a rule can set, in the order the file is written in.
RULE_KEYS = (
    "ha_type", "device_class", "access", "unit", "scale", "precision", "min", "max", "choices", "no_value",
    "device", "fast", "text_encoding", "end_of_day",
)


@dataclass(frozen=True, slots=True)
class Rule:
    """Properties for all variables whose names match a pattern."""

    match: str
    properties: dict[str, object] = field(default_factory=dict)

    def matches(self, name: str) -> dict[str, str] | None:
        """The words the pattern kept from ``name``; None when it does not match."""
        found = _rule_regex(self.match).fullmatch(name)
        return found.groupdict() if found else None


@dataclass(frozen=True, slots=True)
class CommandPattern:
    """Names of the command variables of an output called ``{name}``."""

    roles: dict[str, str]


@dataclass(frozen=True, slots=True)
class ConfigFile:
    modules: tuple[ModuleConfig, ...] = ()
    text_encoding: str = "auto"
    strip: tuple[str, ...] = ()
    patterns: tuple[CommandPattern, ...] = ()
    # the variable lists, named like their keys in the file
    custom: tuple[VariableConfig, ...] = ()  # described by the user, never rewritten
    rules: tuple[Rule, ...] = ()
    io: tuple[VariableConfig, ...] = ()  # a module's input or output
    linked: tuple[VariableConfig, ...] = ()  # an output's commands, a button's counters
    other: tuple[VariableConfig, ...] = ()  # the rest, offered as disabled entities

    @property
    def variables(self) -> tuple[VariableConfig, ...]:
        return self.custom + self.io + self.linked + self.other

    def shown(self, channel: ChannelConfig, role: str) -> tuple[str | None, str | None]:
        """What an input or output is in Home Assistant: (type of entity,
        device class). Each is its own key, else what a rule gives the
        variable at its address, where that fits it. A light has no class."""
        rules = self.rule_properties(channel.var) if channel.var is not None else {}

        def of(own: str | None, key: str, possible: dict[str, tuple[str, ...]]) -> str | None:
            if own is not None:
                return own
            wanted = rules.get(key)
            return wanted if wanted in possible.get(role, ()) else None

        ha_type = of(channel.ha_type, "ha_type", HA_TYPES_BY_ROLE)
        if ha_type == "light" and channel.ha_type is None and channel.device_class is not None:
            ha_type = None  # its own class of a switch comes before a rule's light
        if ha_type == "light":
            return ha_type, None
        return ha_type, of(channel.device_class, "device_class", DEVICE_CLASSES_BY_ROLE)

    def rule_properties(self, name: str) -> dict[str, object]:
        """What the rules set for one variable: each property from the last rule."""
        properties: dict[str, object] = {}
        for rule in self.rules:
            if rule.matches(name) is not None:
                properties.update(rule.properties)
        return properties


# The rules a new file starts with: what a relay or an input is, told by the
# name its variable has in the PLC program (English, Czech and Slovak words).
DEFAULT_RULES = tuple(
    Rule(f"*{word}*", {key: value})
    for key, value, words in (
        ("ha_type", "light", ("light", "lamp", "svetl", "světl")),
        ("device_class", "motion", ("pir", "motion", "pohyb")),
        ("device_class", "opening", ("magnet",)),
    )
    for word in words
)

# The patterns a new file starts with: command variables named after the
# output's own variable, without its "state_" prefix.
DEFAULT_STRIP = ("state_",)
DEFAULT_PATTERNS = (
    CommandPattern(
        {"on": "{name}_ON", "off": "{name}_OFF", "toggle": "{name}_TRIG", "level": "{name}"}
    ),
)


def _rule_regex(pattern: str) -> re.Pattern[str]:
    """``*`` is any run of characters, ``{word}`` a run kept under that name;
    everything else is itself. The whole name must match, in any case."""
    parts: list[str] = []
    position = 0
    for found in _RULE_WORD_RE.finditer(pattern):
        parts.append(re.escape(pattern[position : found.start()]))
        word = found.group(1)
        parts.append(f"(?P<{word}>.+?)" if word else ".*")
        position = found.end()
    parts.append(re.escape(pattern[position:]))
    return re.compile("".join(parts), re.IGNORECASE)


def channels_by_key(info: RuntimeModelInfo) -> dict[str, ModuleChannel]:
    """The inputs and outputs of a module type, by their key in the file."""
    return {
        channel.file_key: channel
        for item in info.inputs + info.outputs
        for channel in item.channels
    }


def has_front_buttons(info: RuntimeModelInfo) -> bool:
    """A front button for each output: only then can one be pressed for it."""
    channels = channels_by_key(info).values()
    buttons = sum(c.role == "local_switch" for c in channels)
    return buttons > 0 and buttons == sum(c.role in ("relay", "dimmer") for c in channels)


# -- reading ---------------------------------------------------------------


class _Map(dict):
    """A mapping of the file, with the line of each key and its text as written."""

    line: int = 0

    def __init__(self) -> None:
        super().__init__()
        self.lines: dict[str, int] = {}
        self.raw: dict[str, str | None] = {}


class _Seq(list):
    line: int = 0

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[int] = []
        self.raw: list[str | None] = []


class _Loader(_BaseLoader):
    def __init__(self, stream) -> None:
        super().__init__(stream)
        self.problems: list[Problem] = []


def _raw(node: yaml.Node) -> str | None:
    if isinstance(node, yaml.ScalarNode) and node.tag != "tag:yaml.org,2002:null":
        return node.value
    return None


def _construct_map(loader: _Loader, node: yaml.MappingNode) -> _Map:
    out = _Map()
    out.line = node.start_mark.line + 1
    for key_node, value_node in node.value:
        line = key_node.start_mark.line + 1
        if not isinstance(key_node, yaml.ScalarNode):
            loader.problems.append(Problem(line, "a key must be a plain word"))
            continue
        # the key as it is written: YAML would read `on` and `off` as yes and no
        key = key_node.value
        if key in out:
            loader.problems.append(Problem(line, f"`{key}` is here twice"))
            continue
        out[key] = loader.construct_object(value_node, deep=True)
        out.lines[key] = line
        out.raw[key] = _raw(value_node)
    return out


def _construct_seq(loader: _Loader, node: yaml.SequenceNode) -> _Seq:
    out = _Seq()
    out.line = node.start_mark.line + 1
    for item in node.value:
        out.append(loader.construct_object(item, deep=True))
        out.lines.append(item.start_mark.line + 1)
        out.raw.append(_raw(item))
    return out


_Loader.add_constructor("tag:yaml.org,2002:map", _construct_map)
_Loader.add_constructor("tag:yaml.org,2002:seq", _construct_seq)


class _Reader:
    def __init__(self) -> None:
        self.problems: list[Problem] = []

    def problem(self, line: int, message: str) -> None:
        self.problems.append(Problem(line, message))

    def keys(self, mapping: _Map, allowed: tuple[str, ...]) -> None:
        for key in mapping:
            if key not in allowed:
                self.problem(
                    mapping.lines[key],
                    f"`{key}` is not a key here (known: {', '.join(allowed)})",
                )

    def mapping(self, parent: _Map, key: str) -> _Map | None:
        value = parent.get(key)
        if value is None:
            return None
        if not isinstance(value, _Map):
            self.problem(parent.lines[key], f"`{key}` must be a group of keys")
            return None
        return value

    def sequence(self, parent: _Map, key: str) -> _Seq:
        value = parent.get(key)
        if value is None:
            return _Seq()
        if not isinstance(value, _Seq):
            self.problem(parent.lines[key], f"`{key}` must be a list")
            return _Seq()
        return value

    def text(self, parent: _Map, key: str, *, required: bool = False) -> str | None:
        if key not in parent or parent.raw.get(key) is None:
            if key in parent and parent[key] is not None:
                self.problem(parent.lines[key], f"`{key}` must be a text")
            elif required:
                self.problem(parent.lines.get(key, parent.line), f"`{key}` is missing")
            return None
        value = parent.raw[key].strip()
        if not value:
            if required:
                self.problem(parent.lines[key], f"`{key}` is empty")
            return None
        return value

    def boolean(self, parent: _Map, key: str) -> bool | None:
        if key not in parent:
            return None
        if not isinstance(parent[key], bool):
            self.problem(parent.lines[key], f"`{key}` must be true or false")
            return None
        return parent[key]

    def choice(self, parent: _Map, key: str, choices: tuple[str, ...]) -> str | None:
        value = self.text(parent, key)
        if value is not None and value not in choices:
            self.problem(
                parent.lines[key],
                f"`{key}: {value}` is not possible here (possible: {', '.join(choices)})",
            )
            return None
        return value


def load_config(text: str) -> ConfigFile:
    """Read and check a whole file. Raises ConfigFileError with every problem.

    A file of an earlier version is read as what it becomes (``migrate_text``).
    """
    loader = _Loader(migrate_text(text))
    try:
        root = loader.get_single_data()
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        line = mark.line + 1 if mark is not None else 1
        raise ConfigFileError(
            [Problem(line, f"not valid YAML: {getattr(err, 'problem', None) or err}")]
        ) from err
    finally:
        loader.dispose()
    reader = _Reader()
    reader.problems.extend(loader.problems)
    if not isinstance(root, _Map):
        raise ConfigFileError([Problem(1, f"the file must start with `version: {VERSION}`")])
    reader.keys(root, ("version", "settings", "modules", "variables"))
    if root.get("version") != VERSION:
        reader.problem(
            root.lines.get("version", 1),
            f"`version: {VERSION}` is expected; this integration reads no other version",
        )

    encoding = "auto"
    settings = reader.mapping(root, "settings")
    if settings is not None:
        reader.keys(settings, ("text_encoding",))
        encoding = reader.text(settings, "text_encoding") or "auto"
        if encoding != "auto":
            try:
                codecs.lookup(encoding)
            except LookupError:
                reader.problem(
                    settings.lines["text_encoding"],
                    f"`{encoding}` is not a text encoding (for example windows-1250)",
                )

    variables = reader.mapping(root, "variables") or _Map()
    reader.keys(variables, ("find_commands", "custom", "rules", "io", "linked", "other"))
    lists = {
        key: _read_variables(reader, reader.sequence(variables, key), key)
        for key in LIST_KEYS
    }
    names: dict[str, int] = {}
    for key, items in lists.items():
        for variable, line in items:
            if variable.name in names:
                reader.problem(
                    line, f"variable `{variable.name}` is already on line {names[variable.name]}"
                )
            else:
                names[variable.name] = line

    strip, patterns = _read_find_commands(reader, reader.mapping(variables, "find_commands"))
    rules = _read_rules(reader, reader.sequence(variables, "rules"))
    modules = _read_modules(reader, reader.sequence(root, "modules"), names)

    channels = {
        f"{module.id}/{key}" for module in modules for key in module.channels
    }
    for key, items in lists.items():
        for variable, line in items:
            if variable.channel is not None and variable.channel not in channels:
                reader.problem(
                    line, f"`channel: {variable.channel}` is not an input or output in this file"
                )

    if reader.problems:
        raise ConfigFileError(reader.problems)
    return ConfigFile(
        modules=tuple(modules),
        text_encoding=encoding,
        strip=strip,
        patterns=patterns,
        custom=tuple(v for v, _ in lists["custom"]),
        rules=rules,
        io=tuple(v for v, _ in lists["io"]),
        linked=tuple(v for v, _ in lists["linked"]),
        other=tuple(v for v, _ in lists["other"]),
    )


def _read_variables(reader: _Reader, items: _Seq, which: str) -> list[tuple[VariableConfig, int]]:
    allowed = {
        "custom": ("var", "address", "type", "access", "name", "enabled"),
        "io": ("var", "address", "type", "access", "channel", "name", "enabled"),
        "linked": ("var", "address", "type", "access", "channel", "linked_by"),
        "other": ("var", "address", "type", "access", "name", "enabled"),
    }[which]
    out: list[tuple[VariableConfig, int]] = []
    for item, line in zip(items, items.lines):
        if not isinstance(item, _Map):
            reader.problem(line, "a variable is `var:`, `address:` and `type:`")
            continue
        before = len(reader.problems)
        reader.keys(item, allowed)
        name = reader.text(item, "var", required=True)
        address = reader.text(item, "address", required=True)
        data_type = reader.text(item, "type", required=True)
        access = reader.choice(item, "access", ACCESS) or "read_write"
        channel = reader.text(item, "channel", required=which == "linked")
        linked_by = reader.choice(item, "linked_by", LINKED_BY)
        if which == "linked" and "linked_by" not in item:
            reader.problem(line, "`linked_by:` is missing (pattern or hand)")
        entity_name = reader.text(item, "name")
        enabled = reader.boolean(item, "enabled")
        register, number, bit = "", 0, None
        if address is not None:
            found = _ADDRESS_RE.match(address)
            if found is None:
                reader.problem(
                    item.lines["address"],
                    f"`{address}` is not an address (for example `R 2040`, or `Y 0.3` for a bit)",
                )
            else:
                register, number = found.group(1), int(found.group(2))
                bit = int(found.group(3)) if found.group(3) is not None else None
        if data_type is not None:
            data_type = data_type.upper()
            try:
                byte_size_for_data_type(data_type, point_name=name or "")
            except ValueError:
                reader.problem(item.lines["type"], f"`{data_type}` is not a type this integration reads")
            else:
                if address is not None and (data_type == "BOOL") != (bit is not None) and register:
                    reader.problem(
                        item.lines["address"],
                        "a BOOL needs its bit (`R 100.2`)"
                        if data_type == "BOOL"
                        else f"a {data_type} has no bit in its address",
                    )
        if channel is not None and _CHANNEL_RE.match(channel) is None:
            reader.problem(item.lines["channel"], "`channel:` is `<module id>/<input or output>`")
        if len(reader.problems) == before:
            out.append(
                (
                    VariableConfig(
                        name=name,
                        register=register,
                        address=number,
                        bit=bit,
                        data_type=data_type,
                        access=access,
                        channel=channel,
                        linked_by=linked_by,
                        entity_name=entity_name,
                        enabled=enabled,
                    ),
                    line,
                )
            )
    return out


def _read_find_commands(
    reader: _Reader, group: _Map | None
) -> tuple[tuple[str, ...], tuple[CommandPattern, ...]]:
    if group is None:
        return (), ()
    reader.keys(group, ("strip", "patterns"))
    strip_items = reader.sequence(group, "strip")
    strip = []
    for raw, line in zip(strip_items.raw, strip_items.lines):
        if raw:
            strip.append(raw)
        else:
            reader.problem(line, "a prefix to strip must be a text")
    patterns = []
    items = reader.sequence(group, "patterns")
    for item, line in zip(items, items.lines):
        if not isinstance(item, _Map) or not item:
            reader.problem(line, "a pattern names command variables, e.g. `on: \"{name}_ON\"`")
            continue
        reader.keys(item, COMMAND_ROLES)
        roles = {}
        for role in COMMAND_ROLES:
            value = reader.text(item, role)
            if value is None:
                continue
            if "{name}" not in value:
                reader.problem(item.lines[role], "a pattern must contain `{name}`")
            roles[role] = value
        patterns.append(CommandPattern(roles))
    return tuple(strip), tuple(patterns)


def _number(reader: _Reader, item: _Map, key: str) -> float | int | None:
    if key not in item:
        return None
    value = item[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        reader.problem(item.lines[key], f"`{key}` must be a number")
        return None
    return value


def _device_class(reader: _Reader, item: _Map, choices: tuple[str, ...]) -> str | None:
    """A ``device_class:`` that is one of ``choices``; the long list of all
    of them is not printed, Home Assistant's documentation has it."""
    value = reader.text(item, "device_class")
    if value is None or value in choices:
        return value
    if len(choices) > 8:
        possible = "one of Home Assistant's device classes, such as " + ", ".join(
            name for name in ("motion", "opening", "temperature", "humidity") if name in choices
        )
    else:
        possible = ", ".join(choices)
    reader.problem(
        item.lines["device_class"],
        f"`device_class: {value}` is not possible here (possible: {possible})",
    )
    return None


def _read_rules(reader: _Reader, items: _Seq) -> tuple[Rule, ...]:
    rules = []
    for item, line in zip(items, items.lines):
        if not isinstance(item, _Map):
            reader.problem(line, "a rule starts with `match:`")
            continue
        reader.keys(item, ("match",) + RULE_KEYS)
        match = reader.text(item, "match", required=True)
        found: dict[str, object] = {
            "ha_type": reader.choice(item, "ha_type", HA_TYPES_IN_RULES),
            "device_class": _device_class(reader, item, DEVICE_CLASSES_IN_RULES),
            "access": reader.choice(item, "access", ("read_only",)),
            "unit": reader.text(item, "unit"),
            "scale": _number(reader, item, "scale"),
            "min": _number(reader, item, "min"),
            "max": _number(reader, item, "max"),
            "device": reader.text(item, "device"),
            "fast": reader.boolean(item, "fast"),
            "end_of_day": reader.boolean(item, "end_of_day"),
        }
        if found["scale"] == 0:
            reader.problem(item.lines["scale"], "`scale` cannot be 0")
        precision = _number(reader, item, "precision")
        if precision is not None:
            if isinstance(precision, int) and 0 <= precision <= 6:
                found["precision"] = precision
            else:
                reader.problem(item.lines["precision"], "`precision` is 0 to 6 decimal places")
        encoding = reader.text(item, "text_encoding")
        if encoding is not None:
            try:
                codecs.lookup(encoding)
                found["text_encoding"] = encoding
            except LookupError:
                reader.problem(item.lines["text_encoding"], f"`{encoding}` is not a text encoding")
        if "choices" in item:
            choices = reader.mapping(item, "choices")
            if choices is not None:
                texts: dict[int, str] = {}
                for key in choices:
                    text = reader.text(choices, key)
                    try:
                        texts[int(key)] = text or ""
                    except ValueError:
                        reader.problem(choices.lines[key], "a choice is `<whole number>: <text>`")
                    if not text:
                        reader.problem(choices.lines[key], "a choice needs its text")
                if len(set(texts.values())) != len(texts):
                    reader.problem(item.lines["choices"], "two choices have the same text")
                if texts:
                    found["choices"] = texts
                else:
                    reader.problem(item.lines["choices"], "`choices` is empty")
        if "no_value" in item:
            values = item["no_value"] if isinstance(item["no_value"], _Seq) else [item["no_value"]]
            if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values) and values:
                found["no_value"] = tuple(values)
            else:
                reader.problem(item.lines["no_value"], "`no_value` is a number or a list of numbers")
        properties = {key: found[key] for key in RULE_KEYS if found.get(key) is not None}
        if match is not None:
            if len(item) == 1:
                reader.problem(line, "the rule sets nothing")
            rules.append(Rule(match=match, properties=properties))
    return tuple(rules)


def _read_modules(reader: _Reader, items: _Seq, variables: dict[str, int]) -> list[ModuleConfig]:
    modules: list[ModuleConfig] = []
    ids: dict[str, int] = {}
    places: dict[tuple[str, str], int] = {}
    for item, line in zip(items, items.lines):
        if not isinstance(item, _Map):
            reader.problem(line, "a module starts with `id:`")
            continue
        reader.keys(
            item, ("id", "type", "cib_address", "position", "name", "var_prefix", "channels")
        )
        module_id = reader.text(item, "id", required=True)
        module_type = reader.text(item, "type", required=True)
        name = reader.text(item, "name", required=True)
        cib_address = reader.text(item, "cib_address")
        position = reader.text(item, "position")
        var_prefix = reader.text(item, "var_prefix")
        if module_id is not None:
            if _ID_RE.match(module_id) is None:
                reader.problem(
                    item.lines["id"],
                    "`id:` may hold small letters, digits and hyphens (for example `sa2-04m-1`)",
                )
            elif module_id in ids:
                reader.problem(item.lines["id"], f"`id: {module_id}` is already on line {ids[module_id]}")
            else:
                ids[module_id] = item.lines["id"]
        info = MODEL_INFOS_BY_TYPE.get(module_type or "")
        if module_type is not None and info is None:
            reader.problem(
                item.lines["type"],
                f"`{module_type}` is not a module type this integration supports "
                f"(supported: {', '.join(sorted(MODEL_INFOS_BY_TYPE))})",
            )
        if cib_address is not None:
            if _CIB_RE.match(cib_address) is None:
                reader.problem(
                    item.lines["cib_address"],
                    "`cib_address:` is the four characters printed on the module (for example 2B3C)",
                )
            cib_address = cib_address.upper()
        if position is not None and _POSITION_RE.match(position) is None:
            reader.problem(item.lines["position"], "`position:` is `<rack>/<slot>/<line>`")
        if cib_address is None and position is None:
            reader.problem(line, "the module needs `cib_address:` (or `position:`)")
        place = (module_type or "", cib_address or f"@{position}")
        if module_type is not None and (cib_address or position):
            if place in places:
                reader.problem(line, f"the same module is already on line {places[place]}")
            else:
                places[place] = line
        channels: dict[str, ChannelConfig] = {}
        channel_items = reader.mapping(item, "channels") or _Map()
        known = channels_by_key(info) if info is not None else {}
        for key, value in channel_items.items():
            key_line = channel_items.lines[key]
            if info is not None and key not in known:
                reader.problem(
                    key_line,
                    f"a {module_type} has no `{key}` (it has: {', '.join(known)})",
                )
                continue
            if not isinstance(value, _Map):
                reader.problem(key_line, f"`{key}` needs at least `name:`")
                continue
            channel = _read_channel(reader, key, value, known.get(key), info, variables)
            if channel is not None:
                channels[key] = channel
        if module_id and module_type and name and info is not None:
            modules.append(
                ModuleConfig(
                    id=module_id,
                    type=module_type,
                    name=name,
                    cib_address=cib_address,
                    position=position,
                    var_prefix=var_prefix,
                    channels=channels,
                )
            )
    return modules


def _read_channel(
    reader: _Reader,
    key: str,
    item: _Map,
    channel: ModuleChannel | None,
    info: RuntimeModelInfo | None,
    variables: dict[str, int],
) -> ChannelConfig | None:
    reader.keys(
        item,
        ("name", "var", "enabled", "ha_type", "device_class", "inverted", "events", "control",
         "commands", "variables"),
    )
    name = reader.text(item, "name", required=True)
    var = reader.text(item, "var")
    enabled = reader.boolean(item, "enabled")
    role = channel.role if channel is not None else None

    def only_for(key_: str, fits: bool, what: str) -> bool:
        if key_ in item and role is not None and not fits:
            reader.problem(item.lines[key_], f"`{key_}:` is only for {what}; `{key}` is not one")
            return False
        return key_ in item

    ha_type = device_class = None
    if "ha_type" in item and role is not None:
        choices = HA_TYPES_BY_ROLE.get(role)
        if choices is None:
            reader.problem(item.lines["ha_type"], f"`{key}` cannot be another type of entity")
        else:
            ha_type = reader.choice(item, "ha_type", choices)
    if "device_class" in item and role is not None:
        choices = DEVICE_CLASSES_BY_ROLE.get(role)
        if choices is None:
            reader.problem(item.lines["device_class"], f"`{key}` has no device class to choose")
        elif ha_type == "light":
            reader.problem(item.lines["device_class"], "a light has no device class")
        else:
            device_class = _device_class(reader, item, choices)
    inverted = False
    if only_for("inverted", role == "input", "an input"):
        inverted = bool(reader.boolean(item, "inverted"))

    def variable(name_: str | None, line: int) -> str | None:
        if name_ is not None and name_ not in variables:
            reader.problem(line, f"variable `{name_}` is not in this file's variable lists")
        return name_

    events: dict[str, EventSource] = {}
    is_button = role == "button" or (role == "input" and device_class == BUTTON_CLASS)
    if only_for("events", is_button, "a button (`device_class: button`)"):
        group = reader.mapping(item, "events") or _Map()
        reader.keys(group, EVENTS)
        for event in EVENTS:
            if event not in group:
                continue
            line = group.lines[event]
            value = group[event]
            if group.raw.get(event) == "scan":
                if event == "double":
                    reader.problem(
                        line, "a double press cannot be scanned; it needs `{counter: NAME}`"
                    )
                else:
                    events[event] = EventSource("scan")
            elif isinstance(value, _Map) and list(value) == ["counter"]:
                counter = variable(reader.text(value, "counter", required=True), value.lines["counter"])
                if counter is not None:
                    events[event] = EventSource("counter", counter)
            else:
                reader.problem(line, f"`{event}:` is `scan` or `{{counter: NAME}}`")

    control = None
    commands: dict[str, str] = {}
    is_output = role in OUTPUT_ROLES
    if only_for("control", is_output, "an output"):
        control = reader.choice(item, "control", CONTROLS)
        if control == "front_button" and info is not None and not has_front_buttons(info):
            reader.problem(
                item.lines["control"], f"a {info.model} has no front button for each output"
            )
    if only_for("commands", is_output, "an output"):
        group = reader.mapping(item, "commands") or _Map()
        reader.keys(group, COMMAND_ROLES)
        for command in COMMAND_ROLES:
            value = variable(reader.text(group, command), group.lines.get(command, 0))
            if value is not None:
                commands[command] = value
    if control == "commands" and not commands and "commands" not in item:
        reader.problem(item.lines["control"], "`control: commands` needs `commands:`")

    extra = []
    extra_items = reader.sequence(item, "variables")
    for raw, line in zip(extra_items.raw, extra_items.lines):
        value = variable(raw, line)
        if value is None:
            reader.problem(line, "a variable's name is expected")
        else:
            extra.append(value)

    if name is None:
        return None
    return ChannelConfig(
        key=key,
        name=name,
        var=var,
        enabled=enabled,
        ha_type=ha_type,
        device_class=device_class,
        inverted=inverted,
        events=events,
        control=control,
        commands=commands,
        variables=tuple(extra),
    )


# -- writing ---------------------------------------------------------------

HEADER = """\
# How this PLC is shown in Home Assistant.
# Change it here and then apply it: Settings -> Devices & services ->
# this PLC -> Configure -> Apply the config file. Nothing changes before that.
"""
_LISTS_COMMENT = "  # Rewritten by the integration (`name:` and `enabled:` are yours):"


def _scalar(value: object) -> str:
    """A value as YAML reads it back: quoted where plain text would be misread."""
    if isinstance(value, bool):
        return "true" if value else "false"
    text = yaml.safe_dump(
        str(value), allow_unicode=True, default_flow_style=True, width=10**9
    ).strip()
    if text.endswith("\n..."):
        text = text[: -len("\n...")].strip()
    return text


def _variable_lines(variable: VariableConfig) -> list[str]:
    lines = [
        f"    - var: {_scalar(variable.name)}",
        f"      address: {variable.address_text}",
        f"      type: {_scalar(variable.data_type)}",
    ]
    if variable.access != "read_write":
        lines.append(f"      access: {variable.access}")
    if variable.channel is not None:
        lines.append(f"      channel: {_scalar(variable.channel)}")
    if variable.linked_by is not None:
        lines.append(f"      linked_by: {variable.linked_by}")
    if variable.entity_name is not None:
        lines.append(f"      name: {_scalar(variable.entity_name)}")
    if variable.enabled is not None:
        lines.append(f"      enabled: {_scalar(variable.enabled)}")
    return lines


def _variable_list(key: str, variables: tuple[VariableConfig, ...]) -> list[str]:
    if not variables:
        return [f"  {key}: []"]
    lines = [f"  {key}:"]
    for variable in variables:
        lines.extend(_variable_lines(variable))
    return lines


def _lists_text(config: ConfigFile) -> str:
    lines = [_LISTS_COMMENT]
    lines.extend(_variable_list("io", config.io))
    lines.extend(_variable_list("linked", config.linked))
    lines.extend(_variable_list("other", config.other))
    return "\n".join(lines) + "\n"


_LIST_KEY_RE = re.compile(r"^  (io|linked|other):")


def replace_variable_lists(text: str, config: ConfigFile) -> str:
    """``text`` with the integration's three lists replaced by those of ``config``.

    The rest of the text stays as the user wrote it, comments and all. That
    needs the lists together at the end, where the integration writes them;
    a file arranged otherwise is written anew as a whole.
    """
    lines = migrate_text(text).split("\n")
    start = next((i for i, line in enumerate(lines) if _LIST_KEY_RE.match(line)), None)
    if start is not None:
        try:
            tail = yaml.load("variables:\n" + "\n".join(lines[start:]), Loader=_BaseLoader)
        except yaml.YAMLError:
            tail = None
        keys = tail.get("variables") if isinstance(tail, dict) and len(tail) == 1 else None
        if isinstance(keys, dict) and set(keys) <= {"io", "linked", "other"}:
            while start and (
                not lines[start - 1].strip() or lines[start - 1].strip() == _LISTS_COMMENT.strip()
            ):
                start -= 1
            return "\n".join(lines[:start]) + "\n\n" + _lists_text(config)
    return dump_config(config)


def module_lines(module: ModuleConfig) -> list[str]:
    """One module as the file's lines."""
    lines: list[str] = []
    lines.append(f"  - id: {_scalar(module.id)}")
    lines.append(f"    type: {_scalar(module.type)}")
    if module.cib_address is not None:
        lines.append(f"    cib_address: {_scalar(module.cib_address)}")
    if module.position is not None:
        lines.append(f"    position: {_scalar(module.position)}")
    lines.append(f"    name: {_scalar(module.name)}")
    if module.var_prefix is not None:
        lines.append(f"    var_prefix: {_scalar(module.var_prefix)}")
    if not module.channels:
        lines.append("    channels: {}")
        return lines
    lines.append("    channels:")
    for key, channel in module.channels.items():
        lines.append(f"      {key}:")
        lines.append(f"        name: {_scalar(channel.name)}")
        if channel.var is not None:
            lines.append(f"        var: {_scalar(channel.var)}")
        if channel.enabled is not None:
            lines.append(f"        enabled: {_scalar(channel.enabled)}")
        if channel.ha_type is not None:
            lines.append(f"        ha_type: {channel.ha_type}")
        if channel.device_class is not None:
            lines.append(f"        device_class: {channel.device_class}")
        if channel.inverted:
            lines.append("        inverted: true")
        if channel.events:
            lines.append("        events:")
            for event, source in channel.events.items():
                how = (
                    "scan"
                    if source.method == "scan"
                    else f"{{counter: {_scalar(source.counter)}}}"
                )
                lines.append(f"          {event}: {how}")
        if channel.control is not None:
            lines.append(f"        control: {channel.control}")
        if channel.commands:
            lines.append("        commands:")
            for role, name in channel.commands.items():
                lines.append(f"          {role}: {_scalar(name)}")
        if channel.variables:
            lines.append("        variables:")
            lines.extend(f"          - {_scalar(name)}" for name in channel.variables)
    return lines


def dump_config(config: ConfigFile) -> str:
    """The file's text, in the fixed order and layout the integration writes."""
    lines = [HEADER.rstrip("\n"), f"version: {VERSION}", "settings:",
             f"  text_encoding: {_scalar(config.text_encoding)}", ""]
    if not config.modules:
        lines.append("modules: []")
    else:
        lines.append("modules:")
    for module in config.modules:
        lines.extend(module_lines(module))
    lines += ["", "variables:", "  find_commands:"]
    if config.strip:
        lines.append("    strip:")
        lines.extend(f"      - {_scalar(prefix)}" for prefix in config.strip)
    else:
        lines.append("    strip: []")
    if config.patterns:
        lines.append("    patterns:")
        for pattern in config.patterns:
            first = True
            for role, name in pattern.roles.items():
                lines.append(f"      {'-' if first else ' '} {role}: {_scalar(name)}")
                first = False
    else:
        lines.append("    patterns: []")
    lines.extend(_variable_list("custom", config.custom))
    if config.rules:
        lines.append("  rules:")
        for rule in config.rules:
            lines.append(f"    - match: {_scalar(rule.match)}")
            for key, value in rule.properties.items():
                if key == "choices":
                    lines.append("      choices:")
                    lines.extend(f"        {number}: {_scalar(text)}" for number, text in value.items())
                elif key == "no_value":
                    lines.append(f"      no_value: [{', '.join(repr(v) for v in value)}]")
                elif isinstance(value, (int, float)) and not isinstance(value, bool):
                    lines.append(f"      {key}: {value!r}")
                else:
                    lines.append(f"      {key}: {_scalar(value)}")
    else:
        lines.append("  rules: []")
    return "\n".join(lines) + "\n\n" + _lists_text(config)
