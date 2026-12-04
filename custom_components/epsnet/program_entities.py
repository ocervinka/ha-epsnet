"""Where the PLC program puts each input and output of a module.

Every input and output gets an address from the program (see program_layout)
and a meaning from the module type's description (its data items in the order
of the program's conversion codes). ``file_catalog`` builds the modules and
the entities from this.
"""

from __future__ import annotations

from dataclasses import replace

from .models import (
    MathFormula,
    ModuleItem,
)
from .program_layout import (
    ProgramItem,
    copied_type,
)

# Where a scanned module's record points at its settings table (BE32 address).
_CHILD_TABLE_POINTER_OFFSET = 0x40
PROGRAM_ENTITY_PREFIX = "io_"

# Bytes a value variable of the map takes, by its data type.
_VALUE_SIZES = {
    "BYTE": 1, "USINT": 1, "SINT": 1,
    "WORD": 2, "INT": 2, "UINT": 2,
    "REAL": 4,
}

# role -> (platform, device_class, unit, diagnostic)
_ROLES: dict[str, tuple[str, str | None, str | None, bool]] = {
    "button": ("binary_sensor", None, None, False),
    "input": ("binary_sensor", None, None, False),
    "local_switch": ("binary_sensor", None, None, False),
    "relay": ("binary_sensor", "power", None, False),
    "led": ("binary_sensor", "light", None, False),
    "tamper": ("binary_sensor", "tamper", None, True),
    "status": ("binary_sensor", None, None, True),
    "temperature": ("sensor", "temperature", "°C", False),
    "analog_temperature": ("sensor", "temperature", "°C", False),
    "dimmer": ("sensor", None, "%", False),
    "humidity": ("sensor", "humidity", "%", False),
}


def _plain_width(definition: ModuleItem) -> int | None:
    """Bytes a flags or single-byte item takes; None for a converted value."""
    bits = [c.bit for c in definition.channels if c.bit is not None]
    if bits:
        return max(bits) // 8 + 1
    return 1 if definition.byte_value else None


def _match_items(
    items: tuple[ModuleItem, ...],
    placed: list[ProgramItem],
    direction: str,
    *,
    extra_ignored: bool,
) -> tuple[list[tuple[ModuleItem, ProgramItem]], str | None]:
    """Pair the descriptor's items with the program's, in order.

    The program copies flags and single bytes as they are and may join
    neighbours into one item, so such a descriptor item takes its bytes from
    the program's item and the next one goes on where it ended. A value takes
    a whole item. The place of a switched-off value takes the descriptor's
    value with it: no entity.
    """
    pairs: list[tuple[ModuleItem, ProgramItem]] = []
    cursor = 0  # the program's item
    used = 0  # bytes of it that earlier descriptor items took
    for definition in items:
        width = _plain_width(definition)
        matched = False
        while cursor < len(placed):
            item = placed[cursor]
            if not item.raw_size:
                if width is None:
                    cursor += 1
                    matched = True
                break
            if width is not None and item.value_type != "REAL" and used + width <= item.size:
                pairs.append((
                    definition,
                    replace(
                        item,
                        address=item.address + used,
                        size=width,
                        value_type=copied_type(width),
                    ),
                ))
                used += width
                if used == item.size:
                    cursor, used = cursor + 1, 0
                matched = True
                break
            if used:
                # the rest of this item is not described: on to the next one
                cursor, used = cursor + 1, 0
                continue
            if width is None and item.value_type in ("REAL", "WORD"):
                pairs.append((definition, item))
                cursor += 1
                matched = True
            break
        if not matched and not definition.optional:
            item = placed[cursor] if cursor < len(placed) else None
            where = f"{item.zone}{item.address}" if item else "the end"
            return [], f"{direction}: item at {where} does not fit the module type"
    if used:
        cursor += 1
    more = sum(1 for item in placed[cursor:] if item.raw_size)
    if more and not extra_ignored:
        return [], f"{direction}: {more} data item(s) more than the module type"
    return pairs, None


def _entry_for(channel, item: ProgramItem) -> tuple[str, str, int, int | None, MathFormula]:
    """(storage, data_type, address, bit, transform) of one channel."""
    if channel.bit is not None:
        return "B", "BOOL", item.address + channel.bit // 8, channel.bit % 8, MathFormula.NONE
    if channel.code is not None:
        return "B", "USINT", item.address, None, MathFormula(f"code_{channel.code}")
    if item.value_type == "REAL":
        return "F", "REAL", item.address, None, MathFormula.NONE
    if item.value_type == "WORD":
        return "W", "INT", item.address, None, channel.raw_scale
    return "B", "USINT", item.address, None, channel.raw_scale
