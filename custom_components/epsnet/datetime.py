"""Date and time platform for EPSNET: the program's variables that can be set."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.datetime import DateTimeEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import EpsnetEntity
from .variable_values import date_time, date_time_seconds


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EpsnetDateTimeEntity(runtime.coordinator, spec, entry_id=entry.entry_id)
        for spec in runtime.catalog.entities_for_platform("datetime")
    )


class EpsnetDateTimeEntity(EpsnetEntity, DateTimeEntity):
    """A date-and-time variable of the PLC program: shows its value and sets it.

    The PLC keeps its own local time with no time zone; it is taken as a time
    of Home Assistant's time zone.
    """

    @property
    def native_value(self) -> datetime | None:
        return date_time(self._state_value, dt_util.get_default_time_zone())

    async def async_set_value(self, value: datetime) -> None:
        seconds = date_time_seconds(value, dt_util.get_default_time_zone())
        await self.coordinator.async_set_scalar(self.spec.set_value_name, seconds)
        self._set_optimistic_state(seconds)
