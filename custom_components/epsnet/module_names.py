"""Default names of modules, inputs and outputs, in Home Assistant's language.

Written into the config file once, when a module first appears there; from
then on the names are the user's text.
"""

from __future__ import annotations

from .models import ModuleChannel

_NAMES = {
    "en": {
        "relay": "Relay {n}",
        "front_button": "Front button {n}",
        "input": "Input {n}",
        "output": "Output {n}",
        "button": "Button {n}",
        "up": "Button {n} up",
        "down": "Button {n} down",
        "green_led": "Green LED {n}",
        "red_led": "Red LED {n}",
        "tamper": "Tamper {n}",
        "temperature": "Temperature",
        "humidity": "Humidity",
        "external_temperature": "External temperature",
        "internal_temperature": "Internal temperature",
        "analog_input": "Analog input {n}",
        "short_press": "Input {n} short press",
        "long_press": "Input {n} long press",
    },
    "cs": {
        "relay": "Relé {n}",
        "front_button": "Tlačítko na modulu {n}",
        "input": "Vstup {n}",
        "output": "Výstup {n}",
        "button": "Tlačítko {n}",
        "up": "Tlačítko {n} nahoru",
        "down": "Tlačítko {n} dolů",
        "green_led": "Zelená LED {n}",
        "red_led": "Červená LED {n}",
        "tamper": "Tamper {n}",
        "temperature": "Teplota",
        "humidity": "Vlhkost",
        "external_temperature": "Externí teplota",
        "internal_temperature": "Vnitřní teplota",
        "analog_input": "Analogový vstup {n}",
        "short_press": "Vstup {n} krátký stisk",
        "long_press": "Vstup {n} dlouhý stisk",
    },
    "sk": {
        "relay": "Relé {n}",
        "front_button": "Tlačidlo na module {n}",
        "input": "Vstup {n}",
        "output": "Výstup {n}",
        "button": "Tlačidlo {n}",
        "up": "Tlačidlo {n} hore",
        "down": "Tlačidlo {n} dole",
        "green_led": "Zelená LED {n}",
        "red_led": "Červená LED {n}",
        "tamper": "Tamper {n}",
        "temperature": "Teplota",
        "humidity": "Vlhkosť",
        "external_temperature": "Externá teplota",
        "internal_temperature": "Vnútorná teplota",
        "analog_input": "Analógový vstup {n}",
        "short_press": "Vstup {n} krátke stlačenie",
        "long_press": "Vstup {n} dlhé stlačenie",
    },
}
NAME_KEYS = frozenset(_NAMES["en"])


def channel_name(channel: ModuleChannel, language: str | None) -> str:
    """The generic name of an input or output ("Relay 1", "Relé 1")."""
    if not channel.name_key:
        return channel.label
    names = _NAMES.get((language or "en").split("-")[0].lower(), _NAMES["en"])
    template = names[channel.name_key]
    return template.format(n=channel.number) if channel.number is not None else template.replace(" {n}", "")


def module_name(model: str, cib_address: str | None) -> str:
    """The generic name of a module: its model and the address printed on it."""
    return f"{model} {cib_address}" if cib_address else model
