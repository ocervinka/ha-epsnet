"""Event platform for EPSNET: the presses of a button, for automations.

A button's event entity fires "single", "double" and "long", each as the
config file says for it:

- ``scan``: Home Assistant watches the input itself. A press released before
  the long-press time is a single press; one still held then is a long press.
  A tap shorter than the time between two reads of the input can be missed.
  A double press cannot be told this way.
- ``{counter: NAME}``: the PLC program tells the presses apart, with its own
  timing, and counts each kind in a variable. The event fires when the
  counter is another value than at the last read: once, however far it went.
  The first value read after a start is only remembered.
"""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import callback
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN
from .entity import EpsnetEntity

# a button held this long is a long press (scan)
LONG_PRESS_SECONDS = 0.8


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EpsnetButtonEventEntity(runtime.coordinator, spec, entry_id=entry.entry_id)
        for spec in runtime.catalog.entities_for_platform("event")
    )


class EpsnetButtonEventEntity(EpsnetEntity, EventEntity):
    """The presses of one button."""

    _attr_device_class = EventDeviceClass.BUTTON

    def __init__(self, coordinator, spec, *, entry_id: str) -> None:
        super().__init__(coordinator, spec, entry_id=entry_id)
        self._attr_event_types = [event for event, _method, _counter in spec.events]
        self._scanned = {event for event, method, _counter in spec.events if method == "scan"}
        self._counters = {
            counter: event for event, method, counter in spec.events if method == "counter"
        }
        self._last_counts: dict[str, object] = {}
        self._pressed = False
        self._long_fired = False
        self._cancel_long = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        for counter in self._counters:
            self.coordinator.add_state_name(counter)

    async def async_will_remove_from_hass(self) -> None:
        self._stop_timer()
        for counter in self._counters:
            self.coordinator.remove_state_name(counter)
        await super().async_will_remove_from_hass()

    def _stop_timer(self) -> None:
        if self._cancel_long is not None:
            self._cancel_long()
            self._cancel_long = None

    def _fire(self, event: str) -> None:
        self._trigger_event(event)
        self.async_write_ha_state()

    @callback
    def _held_long(self, _now) -> None:
        self._cancel_long = None
        self._long_fired = True
        self._fire("long")

    @callback
    def _handle_coordinator_update(self) -> None:
        data = self.coordinator.data or {}
        for counter, event in self._counters.items():
            value = data.get(counter)
            if value is None:
                continue
            last = self._last_counts.get(counter)
            self._last_counts[counter] = value
            if last is not None and value != last:
                self._fire(event)
        if self._scanned:
            value = data.get(self.spec.state_name)
            if value is not None:
                self._scan(bool(value))

    def _scan(self, pressed: bool) -> None:
        if pressed == self._pressed:
            return
        self._pressed = pressed
        if pressed:
            self._long_fired = False
            if "long" in self._scanned:
                self._cancel_long = async_call_later(
                    self.hass, LONG_PRESS_SECONDS, self._held_long
                )
            return
        self._stop_timer()
        if not self._long_fired and "single" in self._scanned:
            self._fire("single")
