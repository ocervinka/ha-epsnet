"""Number platform for EPSNET: the program's numeric variables that can be set."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode

from .const import DOMAIN
from .entity import EpsnetEntity
from .variable_values import (
    DURATION,
    DURATION_RANGE,
    duration_milliseconds,
    duration_seconds,
)

# What each integer type can hold.
_INTEGER_RANGES = {
    "BYTE": (0, 255),
    "USINT": (0, 255),
    "SINT": (-128, 127),
    "INT": (-32768, 32767),
    "UINT": (0, 65535),
    "WORD": (0, 65535),
    "DINT": (-(2**31), 2**31 - 1),
    "UDINT": (0, 2**32 - 1),
    "DWORD": (0, 2**32 - 1),
}
# A real has no limits worth naming; these keep the input field usable.
_REAL_RANGE = (-1e9, 1e9)
_REAL_STEP = 0.01


def readable_real(value):
    """A REAL as the program wrote it: 21.3, not 21.299999237060547.

    The PLC's REAL has seven significant digits; the rest is noise of the
    conversion to Home Assistant's longer float.
    """
    if isinstance(value, float):
        return float(f"{value:.7g}")
    return value


def shown_number(value, spec, *, is_real: bool):
    """A number of the PLC as an entity shows it: None for a value that means
    "no value", scaled when the config file gives a scale."""
    if value is None or isinstance(value, (str, bool)):
        return None
    if any(value == nothing for nothing in spec.no_value):
        return None
    if is_real:
        value = readable_real(value)
    if spec.scale:
        value = float(f"{value * spec.scale:.10g}")
    return value


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        (EpsnetDurationEntity if spec.variable_kind == DURATION else EpsnetNumberEntity)(
            runtime.coordinator, spec, entry_id=entry.entry_id
        )
        for spec in runtime.catalog.entities_for_platform("number")
    )


class EpsnetNumberEntity(EpsnetEntity, NumberEntity):
    """A numeric variable of the PLC program: shows its value and sets it."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, spec, *, entry_id: str) -> None:
        super().__init__(coordinator, spec, entry_id=entry_id)
        data_type = coordinator.catalog.entries_by_name[spec.state_name].data_type.upper()
        self._is_real = data_type == "REAL"
        low, high = _INTEGER_RANGES.get(data_type, _REAL_RANGE)
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._is_integer = data_type in _INTEGER_RANGES
        self._scale = spec.scale or 1
        step = 1 if self._is_integer else _REAL_STEP
        if spec.scale:
            # the limits and the step of the PLC's value, as the value shown
            low, high = sorted((low * self._scale, high * self._scale))
            step = abs(step * self._scale)
        if spec.precision is not None:
            step = 10**-spec.precision
        self._attr_native_min_value = low if spec.min_value is None else spec.min_value
        self._attr_native_max_value = high if spec.max_value is None else spec.max_value
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = spec.native_unit_of_measurement
        self._attr_device_class = spec.device_class

    @property
    def native_value(self) -> float | int | None:
        return shown_number(self._state_value, self.spec, is_real=self._is_real)

    async def async_set_native_value(self, value: float) -> None:
        if self.spec.set_value_name is None:
            return
        raw = value / self._scale
        new = round(raw) if self._is_integer else float(raw)
        await self.coordinator.async_set_scalar(self.spec.set_value_name, new)
        self._set_optimistic_state(new)


class EpsnetDurationEntity(EpsnetEntity, NumberEntity):
    """A variable of the PLC program as a duration, in seconds."""

    _attr_mode = NumberMode.BOX
    _attr_device_class = "duration"
    _attr_native_unit_of_measurement = "s"
    _attr_native_min_value, _attr_native_max_value = DURATION_RANGE
    _attr_native_step = 0.001

    @property
    def native_value(self) -> float | None:
        return duration_seconds(self._state_value)

    async def async_set_native_value(self, value: float) -> None:
        milliseconds = duration_milliseconds(value)
        await self.coordinator.async_set_scalar(self.spec.set_value_name, milliseconds)
        self._set_optimistic_state(milliseconds)
