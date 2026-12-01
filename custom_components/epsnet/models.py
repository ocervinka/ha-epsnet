"""Pure data models for the EPSNET integration."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .program_layout import ProgramIoLayout

ScalarValue = bool | float | int | str


@dataclass(frozen=True, slots=True)
class EpsnetReadMetrics:
    """One completed transport read batch."""

    duration_seconds: float
    point_count: int
    packet_count: int
    mode: str
    span_count: int | None = None
    # Per-block (per-span) request->reply timing within this batch.
    block_min_seconds: float | None = None
    block_avg_seconds: float | None = None
    block_max_seconds: float | None = None


# Bytes of each elementary type in the PLC's memory. A duration (TIME) and a
# time of day (TOD) are a count of milliseconds; a date and a date with time are
# an 8-byte floating-point count of seconds since 1970, in the PLC's local time.
_BYTE_SIZES = {
    "BOOL": 1,
    "BYTE": 1,
    "USINT": 1,
    "SINT": 1,
    "INT": 2,
    "UINT": 2,
    "WORD": 2,
    "DINT": 4,
    "UDINT": 4,
    "DWORD": 4,
    "REAL": 4,
    "TIME": 4,
    "TOD": 4,
    "TIME_OF_DAY": 4,
    "LREAL": 8,
    "DATE": 8,
    "DT": 8,
    "DATE_AND_TIME": 8,
}

_INT_TYPES = frozenset(
    {"BYTE", "USINT", "SINT", "INT", "UINT", "WORD", "DINT", "UDINT", "DWORD",
     "TIME", "TOD", "TIME_OF_DAY"}
)
_FLOAT_TYPES = frozenset({"REAL", "LREAL", "DATE", "DT", "DATE_AND_TIME"})
SIGNED_INT_TYPES = frozenset({"SINT", "INT", "DINT", "TIME", "TOD", "TIME_OF_DAY"})

_STRING_RE = re.compile(r"^STRING\[(\d+)\]$")


def string_length(data_type: str) -> int | None:
    """Characters a ``STRING[n]`` holds; None for any other type."""
    match = _STRING_RE.match(data_type.upper())
    return int(match.group(1)) if match else None


class ValueKind(StrEnum):
    """Supported scalar value kinds."""

    BOOL = "bool"
    FLOAT = "float"
    INT = "int"
    STRING = "string"


def _value_kind_for_data_type(data_type: str) -> ValueKind:
    normalized = data_type.upper()
    if normalized == "BOOL":
        return ValueKind.BOOL
    if normalized in _FLOAT_TYPES:
        return ValueKind.FLOAT
    if normalized in _INT_TYPES:
        return ValueKind.INT
    return ValueKind.STRING


def byte_size_for_data_type(data_type: str, *, point_name: str) -> int:
    """Bytes a value of the type takes; a string has one more for its end mark."""
    normalized = data_type.upper()
    size = _BYTE_SIZES.get(normalized)
    if size is not None:
        return size
    length = string_length(normalized)
    if length is not None:
        return length + 1
    raise ValueError(f"Unsupported data type {data_type!r} for {point_name!r}")


@dataclass(frozen=True, slots=True)
class PubEntry:
    """One line from a .pub mapping file."""

    name: str
    register: str
    storage: str
    address: int
    bit: int | None
    data_type: str
    access: str
    line_number: int
    is_virtual: bool = False
    # for a text: the code page it is read in; None = UTF-8 when the bytes
    # are valid UTF-8, else Windows-1250
    text_encoding: str | None = None


    @property
    def readable(self) -> bool:
        """Return True when the exported variable can be read."""
        return self.access in {"PUB_OUT", "PUB_INOUT"}

    @property
    def writable(self) -> bool:
        """Return True when the exported variable can be written."""
        return self.access in {"PUB_IN", "PUB_INOUT"}

    @property
    def value_kind(self) -> ValueKind:
        """Return the high-level Python value kind."""
        return _value_kind_for_data_type(self.data_type)

    @property
    def byte_size(self) -> int:
        """Return the exported byte width for this value."""
        return byte_size_for_data_type(self.data_type, point_name=self.name)

    def to_point(
        self,
        *,
        key: str | None = None,
        name: str | None = None,
        device_key: str | None = None,
        source: str = "pub",
    ) -> EpsnetPoint:
        """Convert this exported variable to a generic addressable point."""
        return EpsnetPoint(
            key=key or self.name,
            name=name or self.name,
            register=self.register,
            storage=self.storage,
            address=self.address,
            bit=self.bit,
            data_type=self.data_type,
            readable=self.readable,
            writable=self.writable,
            device_key=device_key,
            source=source,
        )


@dataclass(frozen=True, slots=True)
class EpsnetPoint:
    """One generic addressable point independent of `.pub` storage."""

    key: str
    name: str
    register: str
    storage: str
    address: int
    bit: int | None
    data_type: str
    readable: bool = True
    writable: bool = False
    device_key: str | None = None
    source: str = "runtime"

    @property
    def value_kind(self) -> ValueKind:
        """Return the high-level Python value kind."""
        return _value_kind_for_data_type(self.data_type)

    @property
    def byte_size(self) -> int:
        """Return the exported byte width for this value."""
        return byte_size_for_data_type(self.data_type, point_name=self.name)


@dataclass(frozen=True, slots=True)
class AddressRange:
    """One concrete occupied address range in the PLC export."""

    register: str
    storage: str
    data_type: str
    start_address: int
    end_address: int


@dataclass(frozen=True, slots=True)
class DeviceEntryDefinition:
    """One abstract entry role that belongs to a detected device type."""

    role: str
    name_pattern: str
    register: str
    storage: str
    data_type: str


@dataclass(frozen=True, slots=True)
class DeviceTypeDefinition:
    """An abstract logical device type inferred from `.pub` exports."""

    key: str
    name: str
    subsystem: str
    entry_definitions: tuple[DeviceEntryDefinition, ...]


@dataclass(frozen=True, slots=True)
class DetectedDeviceEntryGroup:
    """One set of entries that share a common role in a detected device."""

    role: str
    register: str
    storage: str
    data_type: str
    access_modes: tuple[str, ...]
    address_ranges: tuple[AddressRange, ...]
    entry_names: tuple[str, ...]


class MathFormula(StrEnum):
    """Supported mathematical transformations for raw hardware values."""

    NONE = "none"
    DIV_10 = "div_10"
    DIV_100 = "div_100"
    MUL_10 = "mul_10"
    MUL_100 = "mul_100"


@dataclass(frozen=True, slots=True)
class ModuleChannel:
    """One channel inside a module data item.

    ``bit`` is set for flags packed into a byte/word item (bit 0 = lowest bit of
    the item's first byte). Value channels have no bit; ``raw_scale`` is applied
    when the program leaves the item raw (a 16-bit integer instead of a REAL the
    firmware already scaled). ``enabled_by_default`` False: the entity starts
    disabled (a channel that often has nothing connected).
    """

    key: str
    label: str
    role: str
    bit: int | None = None
    raw_scale: MathFormula = MathFormula.NONE
    enabled_by_default: bool = True
    # In the config file: the channel's key under ``channels:`` (short, after
    # the label printed on the module; never changed once released), and what
    # its default name is made of (``module_names``). Derived from the label
    # and the role when not given.
    file_key: str = ""
    name_key: str = ""
    number: int | None = None

    def __post_init__(self) -> None:
        file_key, name_key, number = _file_identity(self)
        if not self.file_key:
            object.__setattr__(self, "file_key", file_key)
        if not self.name_key:
            object.__setattr__(self, "name_key", name_key)
        if self.number is None:
            object.__setattr__(self, "number", number)


_LABEL_RE = re.compile(r"^(.*?)\s*(\d+)?$")
_NAME_KEYS = {
    ("relay", ""): "relay",
    ("local_switch", ""): "front_button",
    ("dimmer", ""): "output",
    ("tamper", ""): "tamper",
    ("input", ""): "input",
    ("input", "CLICK"): "short_press",
    ("input", "PRESS"): "long_press",
    ("button", ""): "button",
    ("button", "UP"): "up",
    ("button", "DOWN"): "down",
    ("led", "GREEN"): "green_led",
    ("led", "RED"): "red_led",
    ("humidity", ""): "humidity",
    ("analog_temperature", ""): "analog_input",
}


def _file_identity(channel: ModuleChannel) -> tuple[str, str, int | None]:
    """(file key, name key, number) of a channel, from its label and role."""
    stem, digits = _LABEL_RE.match(channel.label).groups()
    number = int(digits) if digits else None
    if channel.role == "analog_temperature":
        number = int(channel.key.rsplit("_", 1)[1])
        return f"ai{number}", "analog_input", number
    if channel.role in ("temperature", "humidity"):
        return channel.key, channel.key, None
    file_key = channel.label.replace(" ", "").lower()
    name_key = _NAME_KEYS.get((channel.role, stem.upper()), _NAME_KEYS.get((channel.role, "")))
    if name_key is None:
        # a flag with a technical label (a status bit): shown as it is
        return file_key, "", None
    return file_key, name_key, number


@dataclass(frozen=True, slots=True)
class ModuleItem:
    """One data item of a module, in the order of the program's conversion codes.

    ``optional`` items may be missing from a program (a part of the module that
    can be switched off); they are skipped when the program's item does not fit.
    ``byte_value`` marks a value item that is a single byte (not a REAL / word).
    """

    channels: tuple[ModuleChannel, ...]
    optional: bool = False
    byte_value: bool = False


def bit_item(role: str, labels: tuple[str | None, ...], *, key_prefix: str) -> ModuleItem:
    """A byte/word item of flags; ``None`` leaves a bit unused."""
    return ModuleItem(
        tuple(
            ModuleChannel(
                key=f"{key_prefix}_{label.lower()}",
                label=label,
                role=role,
                bit=bit,
            )
            for bit, label in enumerate(labels)
            if label is not None
        )
    )


def value_item(
    key: str,
    label: str,
    role: str,
    raw_scale: MathFormula = MathFormula.NONE,
    *,
    optional: bool = False,
    byte_value: bool = False,
    enabled_by_default: bool = True,
) -> ModuleItem:
    return ModuleItem(
        (
            ModuleChannel(
                key=key,
                label=label,
                role=role,
                raw_scale=raw_scale,
                enabled_by_default=enabled_by_default,
            ),
        ),
        optional=optional,
        byte_value=byte_value,
    )


@dataclass(frozen=True, slots=True)
class RuntimeModelInfo:
    """Manufacturer metadata resolved from a runtime unit code."""

    unit_code: int
    manufacturer: str
    model: str
    type_key: str
    subsystem: str
    description: str
    # The module's data items in conversion-code order (inputs in X, outputs in Y).
    inputs: tuple[ModuleItem, ...] = ()
    outputs: tuple[ModuleItem, ...] = ()
    # the program may hold more items after the described ones (internal data)
    extra_items_ignored: bool = False
    # Home Assistant may act as a press of the module's buttons (write a 1
    # into the input). Off for a module whose buttons are not confirmed.
    buttons_pressable: bool = True


@dataclass(frozen=True, slots=True)
class RuntimeDiscoveryRecord:
    """One generic token/meta pair from the public discovery map."""

    token: int
    meta: int


@dataclass(frozen=True, slots=True)
class RuntimeExactDescriptor:
    """One exact runtime descriptor block read from the public discovery map."""

    token: int
    length: int
    family_word: int
    runtime_unit_code: int
    reserved_word: int
    text: str
    display_name: str | None
    compact_model_code: str | None
    instance_code: str | None
    suffix_code: str | None
    trailer_word: int
    raw_hex: str


@dataclass(frozen=True, slots=True)
class RuntimeDiscoveredDevice:
    """One physical device discovered directly from the live PLC."""

    key: str
    group_token: int
    group_label: str
    group_marker: int
    group_kind: int
    runtime_index: int
    slot_index: int
    child_token: int
    runtime_type_code: int
    model_info: RuntimeModelInfo
    child_record_hex: str | None = None
    exact_descriptor: RuntimeExactDescriptor | None = None

    @property
    def program_position(self) -> int | None:
        """Return the module's position in the PLC program's hardware list.

        Read from the child record (little-endian word at +0x3e). The PLC lays
        the modules' data out in the X/Y images in this order -- not in CIB slot
        or runtime-index order -- so it is what pairs same-model modules with
        the published variables. ``None`` if the record was not read.
        """
        if not self.child_record_hex:
            return None
        record = bytes.fromhex(self.child_record_hex)
        if len(record) < 0x40:
            return None
        return int.from_bytes(record[0x3E:0x40], "little")

    @property
    def manufacturer(self) -> str:
        """Return the resolved manufacturer label."""
        return self.model_info.manufacturer

    @property
    def model(self) -> str:
        """Return the exact resolved manufacturer model."""
        return self.model_info.model

    @property
    def type_key(self) -> str:
        """Return the generic device family used by the catalog matcher."""
        return self.model_info.type_key

    @property
    def subsystem(self) -> str:
        """Return the Home Assistant subsystem for this device family."""
        return self.model_info.subsystem

    @property
    def unit_code(self) -> int:
        """Return the decimal manufacturer unit code."""
        return self.model_info.unit_code

    @property
    def description(self) -> str:
        """Return a short device-family description."""
        return self.model_info.description

    @property
    def registry_key(self) -> str:
        """Return a stable runtime-derived registry key for this physical slot."""
        return f"runtime_{self.group_token:08x}_{self.slot_index:02d}"

    @property
    def suggested_name(self) -> str:
        """Return a generic runtime-only display name for this device."""
        if self.exact_descriptor is not None and self.exact_descriptor.display_name:
            base_name = self.exact_descriptor.display_name
        else:
            base_name = self.model
        return f"{base_name} slot {self.slot_index:02d}"


@dataclass(frozen=True, slots=True)
class RuntimeCibGroup:
    """One discovered CIB bus group with its parsed runtime inventory."""

    token: int
    meta: int
    label: str
    marker: int
    kind: int
    header_hex: str
    slot_map: tuple[int, ...]
    devices: tuple[RuntimeDiscoveredDevice, ...]
    off_in: int = 0
    off_out: int = 0
    in_len: int = 0
    out_len: int = 0

    @property
    def occupied_slot_count(self) -> int:
        """Return how many slots are populated in this group."""
        return sum(slot != 0x7F for slot in self.slot_map)

    @property
    def empty_slot_count(self) -> int:
        """Return how many slots are empty in this group."""
        return len(self.slot_map) - self.occupied_slot_count


@dataclass(frozen=True, slots=True)
class RuntimeInventory:
    """The complete live hardware topology snapshot from the PLC."""

    controller_identity: str
    root_identity: str
    root_tokens: tuple[int, ...]
    group_table_token: int
    groups: tuple[RuntimeCibGroup, ...]
    devices: tuple[RuntimeDiscoveredDevice, ...]
    root_records: tuple[RuntimeDiscoveryRecord, ...] = ()
    cpu_off_in: int = 0
    cpu_off_out: int = 0
    # (label, hex) of the raw discovery reads, kept for the diagnostics download
    # so layouts from other PLC models can be analysed from a user report.
    raw_reads: tuple[tuple[str, str], ...] = ()
    # I/O layout decoded from the PLC program (None = not read)
    program_layout: ProgramIoLayout | None = None


@dataclass(frozen=True, slots=True)
class DetectedDevice:
    """A logical device recognized by matching .pub entries to model signatures."""

    key: str
    name: str
    type_key: str
    model: str
    subsystem: str
    manufacturer: str = "Teco"
    unit_code: int | None = None
    runtime_type_code: int | None = None
    runtime_group_token: int | None = None
    runtime_child_token: int | None = None
    runtime_slot_index: int | None = None
    runtime_index: int | None = None
    discovery_source: str = "pub_file"
    entry_names: tuple[str, ...] = ()
    entry_groups: tuple[DetectedDeviceEntryGroup, ...] = ()
    entity_keys: tuple[str, ...] = ()
    # how the map's variables found their module: "address" (they sit in its
    # inputs / outputs) or "order" (by name and module order, where the PLC
    # program's layout does not place them)
    paired_by: str | None = None

    @property
    def registry_keys(self) -> tuple[str, ...]:
        """Return the stable identifiers for the Home Assistant device registry.

        A device named by the variable map is identified by its map key only:
        which CIB slot it pairs with is derived, and must not change its
        identity. Modules the map gives no name are identified by their slot
        (``key`` is the runtime registry key for them).
        """
        return (self.key,)

    @property
    def runtime_registry_key(self) -> str:
        """Return the key used to link this device to its runtime discovery record."""
        return f"runtime_{self.runtime_group_token:08x}_{self.runtime_slot_index:02d}"


@dataclass(frozen=True, slots=True)
class EntitySpec:
    """A Home Assistant entity derived from one or more `.pub` entries."""

    key: str
    platform: str
    name: str
    state_name: str
    value_kind: ValueKind
    on_command_name: str | None = None
    off_command_name: str | None = None
    # a command variable that flips the output: pressed when it is not as wanted
    toggle_command_name: str | None = None
    set_value_name: str | None = None
    device_class: str | None = None
    native_unit_of_measurement: str | None = None
    enabled_by_default: bool = True
    supports_brightness: bool = False
    brightness_scale: float = 100.0
    device_key: str | None = None
    transform_read: MathFormula = MathFormula.NONE
    transform_write: MathFormula = MathFormula.NONE
    diagnostic: bool = False
    # placed from the PLC program's I/O layout (not from the variable map)
    from_program: bool = False
    # a published variable no module entity uses, offered as it is: its value,
    # written directly when the variable lies in the program's memory
    variable: bool = False
    # what a time, date or text variable is shown as (variable_values); None
    # for a variable shown as the number or the bit it is
    variable_kind: str | None = None
    # the input that is written to act as a press: a wall button's own input
    # (a button entity), or the front button of a relay or dimmer output that
    # has no command variables (a switch that presses it to change the output)
    press_name: str | None = None
    # the state is a module's output that has no command variables: a value
    # written into it stays unless the PLC program assigns that output itself
    direct_output: bool = False
    # an input shown the other way round: on when the input is off
    inverted: bool = False
    # the entity that acts as a press of a button: the button's own name
    press_of: str | None = None
    # A variable, by the rules of the config file: the value shown is the PLC's
    # times ``scale``; decimal places; limits of a number that is set; texts
    # for whole numbers; values that mean "no value"; read on the fast lane;
    # a time of day whose 23:59:59 is written as 24:00:00.
    scale: float | None = None
    precision: int | None = None
    min_value: float | None = None
    max_value: float | None = None
    choices: tuple[tuple[int, str], ...] = ()
    no_value: tuple[float, ...] = ()
    fast: bool = False
    end_of_day: bool = False
    # an event entity of a button: (event, "scan" or "counter", counter variable)
    events: tuple[tuple[str, str, str | None], ...] = ()
    # the entity's name is "<this> <a word from the translations>"
    name_of: str | None = None


@dataclass(frozen=True, slots=True)
class EntityCatalog:
    """All parsed entries and supported Home Assistant entity definitions."""

    entries_by_name: dict[str, PubEntry]
    device_types_by_key: dict[str, DeviceTypeDefinition]
    devices_by_key: dict[str, DetectedDevice]
    entities: tuple[EntitySpec, ...]
    state_names: tuple[str, ...]
    runtime_inventory: RuntimeInventory
    unmatched_runtime_devices: tuple[RuntimeDiscoveredDevice, ...] = ()
    unmatched_pub_devices: tuple[DetectedDevice, ...] = ()
    # Modules found on the bus whose type code has no definition yet. They get
    # no device and no entities; they are reported to the user instead.
    unsupported_runtime_devices: tuple[RuntimeDiscoveredDevice, ...] = ()
    # per program device line: what was made of it (diagnostics)
    program_report: tuple[dict[str, object], ...] = ()
    # inputs / outputs placed from the program that took a map variable's name
    channels_named_by_map: int = 0

    @property
    def variable_entity_count(self) -> int:
        """How many of the program's variables are offered as entities of their own."""
        return sum(1 for entity in self.entities if entity.variable)

    def entities_for_platform(self, platform: str) -> tuple[EntitySpec, ...]:
        """Return all entity specs for one Home Assistant platform."""
        return tuple(entity for entity in self.entities if entity.platform == platform)

    def state_entries(self) -> tuple[PubEntry, ...]:
        """Return unique state entries in polling order."""
        return tuple(self.entries_by_name[name] for name in self.state_names)
