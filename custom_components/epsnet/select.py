"""Select platform for EPSNET: a variable whose values the config file gives texts for."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity

from .const import DOMAIN
from .entity import EpsnetEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EpsnetChoiceEntity(runtime.coordinator, spec, entry_id=entry.entry_id)
        for spec in runtime.catalog.entities_for_platform("select")
    )


class EpsnetChoiceEntity(EpsnetEntity, SelectEntity):
    """A whole-number variable of the PLC program, shown and set by the texts
    a rule of the config file gives its values (``choices:``).

    A value without a text shows as unknown; only the listed ones can be set.
    """

    def __init__(self, coordinator, spec, *, entry_id: str) -> None:
        super().__init__(coordinator, spec, entry_id=entry_id)
        self._texts = dict(spec.choices)
        self._numbers = {text: number for number, text in spec.choices}
        self._attr_options = list(self._numbers)

    @property
    def current_option(self) -> str | None:
        value = self._state_value
        return self._texts.get(value) if isinstance(value, int) else None

    async def async_select_option(self, option: str) -> None:
        number = self._numbers[option]
        await self.coordinator.async_set_scalar(self.spec.set_value_name, number)
        self._set_optimistic_state(number)
