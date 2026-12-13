"""Sensor platform for EPSNET."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.components.sensor.const import DEVICE_CLASS_STATE_CLASSES
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .coordinator import EpsnetPollMetricsSnapshot
from .const import DOMAIN
from .entity import EpsnetEntity
from .number import shown_number
from .variable_values import (
    DATE,
    DATE_TIME,
    DURATION,
    TIME_OF_DAY,
    calendar_date,
    date_time,
    duration_seconds,
    time_of_day,
)

# (metric_key, unit, device_class). The metric key doubles as the translation
# key (entity.sensor.<key>.name in translations/*.json). Duration metrics report
# ms; the block count is a plain measurement with no unit/device_class.
_MS = "ms"
_DURATION = "duration"
_POLL_METRIC_SENSORS = (
    ("average_read_duration_ms", _MS, _DURATION),
    ("minimum_read_duration_ms", _MS, _DURATION),
    ("maximum_read_duration_ms", _MS, _DURATION),
    ("average_cycle_duration_ms", _MS, _DURATION),
    ("minimum_cycle_duration_ms", _MS, _DURATION),
    ("maximum_cycle_duration_ms", _MS, _DURATION),
    ("average_block_duration_ms", _MS, _DURATION),
    ("minimum_block_duration_ms", _MS, _DURATION),
    ("maximum_block_duration_ms", _MS, _DURATION),
    ("block_count", None, None),
)


POLL_METRIC_KEYS = tuple(key for key, _unit, _class in _POLL_METRIC_SENSORS)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    entities = list(
        (EpsnetVariableSensorEntity if spec.variable else EpsnetTemperatureSensorEntity)(
            runtime.coordinator, spec, entry_id=entry.entry_id
        )
        for spec in runtime.catalog.entities_for_platform("sensor")
    )
    entities.extend(
        EpsnetPollMetricSensorEntity(
            runtime.coordinator,
            entry_id=entry.entry_id,
            metric_key=metric_key,
            unit=unit,
            device_class=device_class,
        )
        for metric_key, unit, device_class in _POLL_METRIC_SENSORS
    )
    async_add_entities(entities)


class EpsnetPollMetricSensorEntity(CoordinatorEntity, SensorEntity):
    """Diagnostic sensor exposing smoothed poll timing metrics."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = True
    _attr_has_entity_name = True
    _attr_state_class = "measurement"
    _attr_suggested_display_precision = 1

    def __init__(
        self,
        coordinator,
        *,
        entry_id: str,
        metric_key: str,
        unit: str | None = "ms",
        device_class: str | None = "duration",
    ) -> None:
        super().__init__(coordinator)
        self._metric_key = metric_key
        self._last_seen_available: bool | None = None
        self._last_seen_metrics_version = -1
        self._attr_translation_key = metric_key
        self._attr_unique_id = f"{entry_id}_{metric_key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        # Counts are whole numbers; durations keep one decimal.
        self._attr_suggested_display_precision = 0 if device_class is None else 1

    @property
    def native_value(self) -> float | None:
        metrics: EpsnetPollMetricsSnapshot = self.coordinator.poll_metrics
        value = getattr(metrics, self._metric_key)
        if value is None:
            return None
        return round(value, 0 if self._attr_device_class is None else 1)

    def _handle_coordinator_update(self) -> None:
        metrics_version = self.coordinator.poll_metrics_version
        available = self.coordinator.last_update_success
        if (
            metrics_version == self._last_seen_metrics_version
            and available == self._last_seen_available
        ):
            return
        self._last_seen_available = available
        self._last_seen_metrics_version = metrics_version
        super()._handle_coordinator_update()


# DS18B20 (the 1-Wire probe behind SDS temperature channels) reports exactly
# 85.0 °C as its power-on/reset value; the PLC passes it through on a bus glitch.
DS18B20_GLITCH_C = 85.0


def filter_ds18b20_glitch(value, last_good):
    """Return `value`, or `last_good` when `value` is the DS18B20 85.0 sentinel."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and float(value) == DS18B20_GLITCH_C:
        return last_good
    return value


class EpsnetTemperatureSensorEntity(EpsnetEntity, SensorEntity):
    """Temperature sensor derived from `.pub` variables."""

    _attr_state_class = "measurement"

    def __init__(self, coordinator, spec, *, entry_id: str) -> None:
        super().__init__(coordinator, spec, entry_id=entry_id)
        self._attr_device_class = spec.device_class
        self._attr_native_unit_of_measurement = spec.native_unit_of_measurement
        if spec.device_class == "temperature":
            # REALs from the PLC carry float noise (22.2999992…); one decimal is the
            # sensors' real resolution. Users can still change it per entity.
            self._attr_suggested_display_precision = 1
        self._last_good: float | int | str | None = None

    @property
    def native_value(self) -> float | int | str | None:
        # Hold the last good reading across a glitch so history has no spikes
        # (a sensor that has only ever glitched stays unknown).
        value = filter_ds18b20_glitch(self._state_value, self._last_good)
        self._last_good = value
        return value


def _state_class(device_class: str | None) -> str:
    """How a number's history is kept: a measurement, unless Home Assistant
    takes its device class for a total only (energy, water, gas)."""
    if device_class is None:
        return "measurement"
    try:
        allowed = {str(item) for item in DEVICE_CLASS_STATE_CLASSES[SensorDeviceClass(device_class)]}
    except (KeyError, ValueError):
        return "measurement"
    for state_class in ("measurement", "total_increasing", "total"):
        if state_class in allowed:
            return state_class
    return sorted(allowed)[0] if allowed else "measurement"


class EpsnetVariableSensorEntity(EpsnetEntity, SensorEntity):
    """A variable of the PLC program that is only shown.

    A number as it is; a time, date or text variable as ``spec.variable_kind``
    says (a time of day as text: a sensor has no such kind of value).
    """

    def __init__(self, coordinator, spec, *, entry_id: str) -> None:
        super().__init__(coordinator, spec, entry_id=entry_id)
        entry = coordinator.catalog.entries_by_name[spec.state_name]
        self._is_real = entry.data_type.upper() == "REAL"
        self._kind = spec.variable_kind
        if self._kind == DURATION:
            self._attr_device_class = "duration"
            self._attr_native_unit_of_measurement = "s"
        elif self._kind == DATE:
            self._attr_device_class = "date"
        elif self._kind == DATE_TIME:
            self._attr_device_class = "timestamp"
        if self._kind is None:
            self._choices = dict(spec.choices)
            if self._choices:
                self._attr_device_class = "enum"
                self._attr_options = list(self._choices.values())
            else:
                self._attr_native_unit_of_measurement = spec.native_unit_of_measurement
                self._attr_device_class = spec.device_class
                if spec.native_unit_of_measurement or spec.device_class:
                    self._attr_state_class = _state_class(spec.device_class)
                self._attr_suggested_display_precision = spec.precision

    @property
    def available(self) -> bool:
        if self._kind == TIME_OF_DAY and time_of_day(self._state_value) is None:
            return False
        return super().available

    @property
    def native_value(self):
        value = self._state_value
        if self._kind == DURATION:
            return duration_seconds(value)
        if self._kind == TIME_OF_DAY:
            moment = time_of_day(value)
            if moment is None:
                return None
            return moment.isoformat(timespec="milliseconds" if moment.microsecond else "seconds")
        if self._kind == DATE:
            return calendar_date(value)
        if self._kind == DATE_TIME:
            return date_time(value, dt_util.get_default_time_zone())
        if self._kind is None and self._choices:
            # a number the file has no text for is no state of the entity
            return self._choices.get(value) if isinstance(value, int) else None
        if isinstance(value, str):
            return value
        return shown_number(value, self.spec, is_real=self._is_real)
