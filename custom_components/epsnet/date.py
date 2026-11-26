"""Date platform for EPSNET: the program's date variables that can be set."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity

from .const import DOMAIN
from .entity import EpsnetEntity
from .variable_values import calendar_date, calendar_date_seconds


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EpsnetDateEntity(runtime.coordinator, spec, entry_id=entry.entry_id)
        for spec in runtime.catalog.entities_for_platform("date")
    )


class EpsnetDateEntity(EpsnetEntity, DateEntity):
    """A date variable of the PLC program: shows its value and sets it."""

    @property
    def native_value(self) -> date | None:
        return calendar_date(self._state_value)

    async def async_set_value(self, value: date) -> None:
        seconds = calendar_date_seconds(value)
        await self.coordinator.async_set_scalar(self.spec.set_value_name, seconds)
        self._set_optimistic_state(seconds)
