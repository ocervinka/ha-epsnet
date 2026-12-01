"""Names shared by what builds the entity catalog and what reads it."""

from __future__ import annotations

from collections import Counter

from .models import EntityCatalog

__all__ = [
    "EntityCatalog",
    "PROGRAM_VARIABLES_DEVICE_KEY",
    "PROGRAM_VARIABLE_KEY_PREFIX",
    "unsupported_module_summary",
]

# The device of the program's variables that no module uses: the PLC itself.
# Its key cannot be a module's id: those end in a number.
PROGRAM_VARIABLES_DEVICE_KEY = "program-variables"
PROGRAM_VARIABLE_KEY_PREFIX = "var:"


def unsupported_module_summary(catalog: EntityCatalog) -> tuple[int, str]:
    """Return (count, "0x0d99 ×11, 0x0c38") for modules with no definition yet."""
    counts = Counter(
        device.runtime_type_code for device in catalog.unsupported_runtime_devices
    )
    codes = ", ".join(
        f"0x{code:04x}" + (f" ×{count}" if count > 1 else "")
        for code, count in sorted(counts.items())
    )
    return sum(counts.values()), codes
