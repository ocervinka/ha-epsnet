"""Time platform for EPSNET: the program's time-of-day variables that can be set."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity

from .const import DOMAIN
from .entity import EpsnetEntity
from .variable_values import time_of_day, time_of_day_milliseconds


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EpsnetTimeEntity(runtime.coordinator, spec, entry_id=entry.entry_id)
        for spec in runtime.catalog.entities_for_platform("time")
    )


class EpsnetTimeEntity(EpsnetEntity, TimeEntity):
    """A variable of the PLC program as a time of day.

    Not available while the variable holds no time of day: 24 hours or more
    (a duration, or a schedule's "end of the day"), or a negative value.
    """

    @property
    def available(self) -> bool:
        return super().available and time_of_day(self._state_value) is not None

    @property
    def native_value(self) -> time | None:
        return time_of_day(self._state_value)

    async def async_set_value(self, value: time) -> None:
        milliseconds = time_of_day_milliseconds(value, end_of_day=self.spec.end_of_day)
        await self.coordinator.async_set_scalar(self.spec.set_value_name, milliseconds)
        self._set_optimistic_state(milliseconds)
