"""The editor: a page in Home Assistant that changes the config file.

The page shows the modules of the file with their inputs and outputs and
sends back what the user changed. Saving writes the changes into the file,
whose other parts stay as they are, and applies the file as Configure does:
first the plan of what changes, then, once the user confirms, the apply.
"""

from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .config_edit import update_text
from .config_file import (
    BUTTON_CLASS,
    COMMAND_ROLES,
    CONTROLS,
    DEVICE_CLASSES_BY_ROLE,
    EVENTS,
    OUTPUT_ROLES,
    ConfigFile,
    ConfigFileError,
    EventSource,
    channels_by_key,
    has_front_buttons,
    load_config,
)
from .catalog import unsupported_module_summary
from .const import (
    CONF_FAST_SCAN_INTERVAL,
    CONF_HOST,
    CONF_MAP,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)

PANEL_URL_PATH = "epsnet"
PANEL_ELEMENT = "epsnet-editor-panel"
_STATIC_URL = "/epsnet_static/editor.js"
_SET_UP = f"{DOMAIN}_editor"

MODULE_FIELDS = ("name",)
CHANNEL_FIELDS = ("name", "enabled", "as", "inverted", "events", "control", "commands")


class EditError(ValueError):
    """An edit the page sent cannot be made."""


def text_version(text: str) -> str:
    """Tells one text of the file from another: an edit is for the text it was made on."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


# -- the edits ---------------------------------------------------------------


def _events(value: Any) -> dict[str, EventSource]:
    if not isinstance(value, dict) or set(value) - set(EVENTS):
        raise EditError("events: single, double and long are expected")
    events = {}
    for event in EVENTS:
        how = value.get(event)
        if how in (None, "", False):
            continue
        if how == "scan":
            events[event] = EventSource("scan")
        elif isinstance(how, dict) and isinstance(how.get("counter"), str) and how["counter"]:
            events[event] = EventSource("counter", how["counter"])
        else:
            raise EditError(f"events: {event} is `scan` or a counter variable")
    return events


def _commands(value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) - set(COMMAND_ROLES):
        raise EditError("commands: on, off, toggle and level are expected")
    return {
        role: value[role].strip()
        for role in COMMAND_ROLES
        if isinstance(value.get(role), str) and value[role].strip()
    }


def _channel_value(field: str, value: Any) -> tuple[str, Any]:
    """(the config's attribute, its value) for one edited key of an input or output."""
    if field == "name":
        if not isinstance(value, str) or not value.strip():
            raise EditError("a name cannot be empty")
        return "name", value.strip()
    if field == "enabled":
        if value is not None and not isinstance(value, bool):
            raise EditError("enabled: true or false is expected")
        return "enabled", value
    if field == "inverted":
        return "inverted", bool(value)
    if field == "events":
        return "events", _events(value)
    if field == "control":
        if value is not None and value not in CONTROLS:
            raise EditError(f"control: one of {', '.join(CONTROLS)} is expected")
        return "control", value or None
    if field == "commands":
        return "commands", _commands(value)
    raise EditError(f"`{field}` cannot be changed here")


# The page has one list, "Shown as", for what the file says in two keys. A
# relay is a switch, a light or a socket; an input is one of its device classes.
_RELAY_WORDS = {
    "switch": ("switch", "switch"),  # (ha_type, device_class) that say it in full
    "light": ("light", None),
    "outlet": ("switch", "outlet"),
}


def shown_choices(role: str) -> tuple[str, ...]:
    """What the page offers for an input or output of ``role``; () for no choice."""
    if role == "relay":
        return tuple(_RELAY_WORDS)
    if role == "input":
        return DEVICE_CLASSES_BY_ROLE["input"]
    return ()


def shown_word(config: ConfigFile, channel, role: str) -> str | None:
    """The page's word for what the file and its rules make of ``channel``;
    None for what it is with nothing said (a switch, a plain on/off sensor)."""
    ha_type, device_class = config.shown(channel, role)
    if role != "relay":
        return device_class
    if ha_type == "light":
        return "light"
    if device_class == "outlet":
        return "outlet"
    return "switch" if ha_type or device_class else None


def _shown_as(config: ConfigFile, channel, role: str, value: Any):
    """``channel`` with the fewest keys of its own that make it ``value``."""
    if value is not None and value not in shown_choices(role):
        raise EditError(f"`{value}` is not something this channel can be shown as")
    if role != "relay" or value is None:
        return replace(channel, ha_type=None, device_class=value)
    ha_type, device_class = _RELAY_WORDS[value]
    implied = "switch"  # what a relay is with nothing said
    for own in ((None, None), (ha_type, None), (None, device_class), (ha_type, device_class)):
        changed = replace(channel, ha_type=own[0], device_class=own[1])
        if (shown_word(config, changed, role) or implied) == value:
            return changed
    return replace(channel, ha_type=ha_type, device_class=device_class)


def _with_linked(config: ConfigFile, target: str, channel) -> ConfigFile:
    """The variable lists after what an input or output uses changed.

    An output uses its command variables, a button the counters of its
    events. A variable from ``other`` it now uses is linked to it, by hand;
    one it no longer uses goes back to ``other``.
    """
    wanted = set(channel.commands.values()) | {
        source.counter for source in channel.events.values() if source.counter
    }
    released = [v for v in config.linked if v.channel == target and v.name not in wanted]
    linked = [v for v in config.linked if v not in released]
    other = list(config.other)
    for name in sorted(wanted):
        found = next((v for v in other if v.name == name), None)
        if found is not None:
            other.remove(found)
            linked.append(
                replace(found, channel=target, linked_by="hand", entity_name=None, enabled=None)
            )
    other.extend(replace(v, channel=None, linked_by=None) for v in released)
    other.sort(key=lambda v: (v.name.lower(), v.name))
    return replace(config, linked=tuple(linked), other=tuple(other))


def edit_config(config: ConfigFile, edits: list[dict[str, Any]]) -> ConfigFile:
    """``config`` with the page's edits made.

    Each edit is ``{"module": id, "key": input or output (None: the module),
    "field": ..., "value": ...}``. What an edit makes pointless goes with it:
    the events of an input that is no longer a button, ``control: commands``
    of an output left without command variables.
    """
    for edit in edits:
        module_id, key, field = edit.get("module"), edit.get("key"), edit.get("field")
        module = next((m for m in config.modules if m.id == module_id), None)
        if module is None:
            raise EditError(f"the file has no module `{module_id}`")
        if key is None:
            if field not in MODULE_FIELDS:
                raise EditError(f"`{field}` of a module cannot be changed here")
            value = edit.get("value")
            if not isinstance(value, str) or not value.strip():
                raise EditError("a name cannot be empty")
            changed = replace(module, name=value.strip())
        else:
            channel = module.channels.get(key)
            if channel is None:
                raise EditError(f"`{module_id}` has no `{key}` in the file")
            role = channels_by_key(module.info)[key].role
            if field == "as":
                channel = _shown_as(config, channel, role, edit.get("value") or None)
            else:
                attribute, value = _channel_value(field, edit.get("value"))
                channel = replace(channel, **{attribute: value})
            if role == "input" and channel.device_class != BUTTON_CLASS and channel.events:
                channel = replace(channel, events={})
            if channel.control == "commands" and not channel.commands:
                channel = replace(channel, control=None)
            changed = replace(module, channels={**module.channels, key: channel})
            config = _with_linked(config, f"{module_id}/{key}", channel)
        config = replace(
            config, modules=tuple(changed if m.id == module_id else m for m in config.modules)
        )
    return config


def edited_text(text: str, edits: list[dict[str, Any]]) -> str:
    """The file's ``text`` with the edits made, read and checked as a whole.

    Raises ConfigFileError when the file, before or after, has errors.
    """
    if not edits:
        load_config(text)
        return text
    changed = update_text(text, edit_config(load_config(text), edits))
    load_config(changed)
    return changed


# -- what the page shows -----------------------------------------------------

@callback
def _entity_ids(hass: HomeAssistant, entry) -> dict[str, str]:
    """The entity of each input, output and variable, by its key."""
    prefix = f"{entry.entry_id}_"
    return {
        item.unique_id.removeprefix(prefix): item.entity_id
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if item.unique_id.startswith(prefix)
    }


@callback
def _entity_facts(hass: HomeAssistant, entry) -> dict[str, dict[str, Any]]:
    """What each entity is in Home Assistant now, by its entity ID."""
    return {
        item.entity_id: {
            "name": item.name or item.original_name,
            "type": item.domain,
            "device_class": item.device_class or item.original_device_class,
            "unit": item.unit_of_measurement,
            "disabled": item.disabled_by is not None,
        }
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }


def editor_view(
    text: str,
    layout,
    entity_ids: dict[str, str],
    language: str | None,
    entity_facts: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The modules of the file's ``text`` as the page shows them."""
    from .file_catalog import _NUMBER_TYPES, _ROLES, place_modules
    from .module_names import channel_name

    config = load_config(text)
    placed = {module.place: module for module in place_modules(layout)}
    modules = []
    for module in config.modules:
        info = module.info
        known = channels_by_key(info)
        in_program = placed.get((module.type, module.cib_address or f"@{module.position}"))
        channels = []
        for key, channel in module.channels.items():
            definition = known[key]
            role = definition.role
            choices = shown_choices(role)
            item: dict[str, Any] = {
                "key": key,
                "label": channel_name(definition, language),
                "role": role,
                "name": channel.name,
                "var": channel.var,
                "enabled": channel.enabled,
                "enabled_default": definition.enabled_by_default and not _ROLES[role][3],
                "placed": in_program is not None and key in in_program.channels,
                "entity_id": entity_ids.get(f"{module.id}_{key}"),
            }
            if choices:
                own = channel.ha_type is not None or channel.device_class is not None
                item["as"] = (shown_word(config, channel, role) or "switch") if own else None
                item["as_choices"] = list(choices)
                # what it is without keys of its own: by the rules, else plain
                item["as_default"] = shown_word(
                    config, replace(channel, ha_type=None, device_class=None), role
                )
            if role == "input":
                item["inverted"] = channel.inverted
            if role in ("input", "button"):
                item["events"] = {
                    event: (
                        "scan" if source.method == "scan" else {"counter": source.counter}
                    )
                    for event, source in channel.events.items()
                }
            if role in OUTPUT_ROLES:
                item["control"] = channel.control
                item["control_choices"] = [
                    control
                    for control in CONTROLS
                    if control != "front_button" or has_front_buttons(info)
                ]
                item["commands"] = dict(channel.commands)
                item["command_roles"] = [
                    command
                    for command in COMMAND_ROLES
                    if command != "level" or role == "dimmer"
                ]
            channels.append(item)
        modules.append(
            {
                "id": module.id,
                "type": module.type,
                "name": module.name,
                "cib_address": module.cib_address,
                "position": module.position,
                "var_prefix": module.var_prefix,
                "in_program": in_program is not None,
                "channels": channels,
            }
        )
    variables = config.variables
    return {
        "modules": modules,
        # variables a command can be: a bit that can be written, a number for a level
        "bits": sorted(
            {v.name for v in variables if v.data_type == "BOOL" and v.access != "read_only"}
        ),
        "numbers": sorted({v.name for v in variables if v.data_type in _NUMBER_TYPES}),
        # what the file holds besides the modules: it is edited in the file only
        "rules": len(config.rules),
        "variables": _variable_rows(config, entity_ids, entity_facts or {}),
    }


def _linked_as(config: ConfigFile) -> dict[str, dict[str, str]]:
    """What each linked variable is to its input or output: a command or a press counter."""
    found: dict[str, dict[str, str]] = {}
    for module in config.modules:
        for channel in module.channels.values():
            for command, name in channel.commands.items():
                found[name] = {"command": command}
            for event, source in channel.events.items():
                if source.counter is not None:
                    found[source.counter] = {"event": event}
    return found


def _variable_rows(
    config: ConfigFile, entity_ids: dict[str, str], entity_facts: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """The file's variables as the page lists them, each with the list it is in."""
    from .catalog import PROGRAM_VARIABLE_KEY_PREFIX
    from .file_catalog import applied_settings

    linked_as = _linked_as(config)
    rows = []
    for which in ("io", "linked", "other", "custom"):
        for variable in getattr(config, which):
            # on a module: the entity of its input or output; else the variable's own
            key = (
                variable.channel.replace("/", "_", 1)
                if variable.channel is not None
                else PROGRAM_VARIABLE_KEY_PREFIX + variable.name
            )
            # a linked variable has no value of its own to show
            entity_id = None if which == "linked" else entity_ids.get(key)
            rows.append(
                {
                    "name": variable.name,
                    "list": which,
                    "register": variable.register,
                    "address": variable.address_text,
                    "type": variable.data_type,
                    "access": variable.access,
                    "channel": variable.channel,
                    "linked_by": variable.linked_by,
                    "linked_as": linked_as.get(variable.name) if which == "linked" else None,
                    "entity_id": entity_id,
                    # what that entity is in Home Assistant now
                    "entity": entity_facts.get(entity_id) if entity_id else None,
                    # what else the rules set for an entity of the variable's own
                    "settings": (
                        applied_settings(variable, config.rule_properties(variable.name))
                        if which in ("other", "custom")
                        else {}
                    ),
                    # the rules whose pattern takes this variable, in the file's order
                    "rules": [
                        {"match": rule.match, "sets": dict(rule.properties)}
                        for rule in config.rules
                        if rule.properties and rule.matches(variable.name) is not None
                    ],
                }
            )
    return rows


# -- the page's commands -----------------------------------------------------


def _problems(err: ConfigFileError) -> list[dict[str, Any]]:
    return [{"line": problem.line, "message": problem.message} for problem in err.problems]


def _entry_and_runtime(hass: HomeAssistant, connection, msg):
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    runtime = hass.data.get(DOMAIN, {}).get(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or runtime is None:
        connection.send_error(msg["id"], "not_loaded", "This PLC is not loaded")
        return None
    return entry, runtime


@websocket_api.websocket_command({vol.Required("type"): "epsnet/editor/entries"})
@websocket_api.require_admin
@callback
def _ws_entries(hass: HomeAssistant, connection, msg) -> None:
    """The PLCs set up, and whether each has a config file."""
    loaded = hass.data.get(DOMAIN, {})
    connection.send_result(
        msg["id"],
        [
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "loaded": entry.entry_id in loaded,
                "file": (
                    loaded[entry.entry_id].config_path if entry.entry_id in loaded else None
                ),
            }
            for entry in hass.config_entries.async_entries(DOMAIN)
        ],
    )


@callback
def _overview(hass: HomeAssistant, entry, runtime) -> dict[str, Any]:
    """The PLC and its entities in a few numbers, for the page's overview."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    disabled = sum(1 for item in entities if item.disabled_by is not None)
    blob = entry.data.get(CONF_MAP)
    if not runtime.pub_enrichment_active:
        names = "none"
    elif isinstance(blob, dict):
        names = str(blob.get("source") or "plc")
    else:
        names = "file"
    unsupported, codes = unsupported_module_summary(runtime.catalog)
    identity = runtime.catalog.runtime_inventory.controller_identity or ""
    return {
        "plc": {
            "title": entry.title,
            "type": identity.split(" ", 1)[0],
            # where the variable names come from: the PLC, an uploaded file, or nowhere
            "names": names,
            "scan_interval": entry.data.get(CONF_SCAN_INTERVAL),
            "fast_scan_interval": entry.data.get(CONF_FAST_SCAN_INTERVAL),
            "unsupported": unsupported,
            "unsupported_codes": codes,
            "host": entry.data.get(CONF_HOST),
            "port": entry.data.get(CONF_PORT),
            "connected": bool(getattr(runtime.coordinator, "last_update_success", False)),
        },
        "entities": {"enabled": len(entities) - disabled, "disabled": disabled},
    }


async def _async_file(hass: HomeAssistant, entry, runtime) -> tuple[str, str] | None:
    """(the file's text, the text applied), with what Home Assistant changed written first."""
    from .config_store import async_read_file, async_write_pending

    if runtime.sync is not None:
        await runtime.sync.async_settle()
    await async_write_pending(hass, entry)
    return await async_read_file(hass, entry)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "epsnet/editor/load",
        vol.Required("entry_id"): str,
        vol.Optional("language"): vol.Any(str, None),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_load(hass: HomeAssistant, connection, msg) -> None:
    """The file as the page shows it; its errors when it cannot be read."""
    found = _entry_and_runtime(hass, connection, msg)
    if found is None:
        return
    entry, runtime = found
    read = await _async_file(hass, entry, runtime)
    if read is None:
        connection.send_result(msg["id"], {"file": None})
        return
    text, applied = read
    result: dict[str, Any] = {
        "file": runtime.config_path,
        "version": text_version(text),
        # the file as it is, for the tab that edits its text; also when it cannot be read
        "text": text,
        "unapplied": text != applied,
        **_overview(hass, entry, runtime),
    }
    try:
        result |= await hass.async_add_executor_job(
            editor_view,
            text,
            runtime.catalog.runtime_inventory.program_layout,
            _entity_ids(hass, entry),
            msg.get("language"),
            _entity_facts(hass, entry),
        )
    except ConfigFileError as err:
        result["problems"] = _problems(err)
    connection.send_result(msg["id"], result)


# what the page changed: edits of single fields, or the file's whole text
_EDITS = {
    vol.Required("entry_id"): str,
    vol.Required("version"): str,
    vol.Exclusive("edits", "change"): [
        {
            vol.Required("module"): str,
            vol.Optional("key"): vol.Any(str, None),
            vol.Required("field"): str,
            vol.Optional("value"): object,
        }
    ],
    vol.Exclusive("text", "change"): str,
}


def checked_text(text: str) -> str:
    """A whole text for the file, read and checked; with the line ends files have.

    Raises ConfigFileError when it has errors.
    """
    text = text.replace("\r\n", "\n")
    if text and not text.endswith("\n"):
        text += "\n"
    load_config(text)
    return text


async def _async_edited(hass: HomeAssistant, connection, msg, entry, runtime) -> str | None:
    """The file's text with the page's edits, or the text the page sent; None when an
    error was sent."""
    read = await _async_file(hass, entry, runtime)
    if read is None:
        connection.send_error(msg["id"], "no_file", "This PLC has no config file yet")
        return None
    if text_version(read[0]) != msg["version"]:
        connection.send_error(
            msg["id"], "file_changed", "The file was changed in the meantime"
        )
        return None
    try:
        if "text" in msg:
            return await hass.async_add_executor_job(checked_text, msg["text"])
        return await hass.async_add_executor_job(edited_text, read[0], msg.get("edits", []))
    except EditError as err:
        connection.send_result(msg["id"], {"problems": [{"line": 0, "message": str(err)}]})
    except ConfigFileError as err:
        connection.send_result(msg["id"], {"problems": _problems(err)})
    return None


@websocket_api.websocket_command({vol.Required("type"): "epsnet/editor/plan", **_EDITS})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_plan(hass: HomeAssistant, connection, msg) -> None:
    """What saving the edits would change. Nothing is written."""
    from .config_apply import async_plan

    found = _entry_and_runtime(hass, connection, msg)
    if found is None:
        return
    entry, runtime = found
    text = await _async_edited(hass, connection, msg, entry, runtime)
    if text is None:
        return
    try:
        plan = await async_plan(hass, entry, runtime, text=text)
    except ConfigFileError as err:
        connection.send_result(msg["id"], {"problems": _problems(err)})
        return
    connection.send_result(
        msg["id"],
        {
            "plan": None
            if plan is None
            else {
                **{name: len(getattr(plan, name)) for name in ("added", "changed", "removed", "replaced", "renamed")},
                "enabled": len(plan.enable),
                "disabled": len(plan.disable),
                "new_modules": len(plan.new_modules),
                "replaced_modules": [list(item) for item in plan.replaced_modules],
            }
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "epsnet/editor/save",
        **_EDITS,
        vol.Optional("rename_entity_ids", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_save(hass: HomeAssistant, connection, msg) -> None:
    """Write the edits into the file and apply it."""
    from .config_apply import async_apply, async_plan
    from .config_store import async_write_file

    found = _entry_and_runtime(hass, connection, msg)
    if found is None:
        return
    entry, runtime = found
    text = await _async_edited(hass, connection, msg, entry, runtime)
    if text is None:
        return
    try:
        plan = await async_plan(hass, entry, runtime, text=text)
    except ConfigFileError as err:
        connection.send_result(msg["id"], {"problems": _problems(err)})
        return
    await async_write_file(hass, entry, text)
    if plan is not None:
        await async_apply(hass, entry, plan, rename_entity_ids=msg["rename_entity_ids"])
    connection.send_result(msg["id"], {"applied": plan is not None})


# -- the page itself ---------------------------------------------------------


async def async_setup_editor(hass: HomeAssistant) -> None:
    """Make the page and its commands available; once, for all PLCs."""
    state = hass.data.setdefault(_SET_UP, {})
    if not state.get("commands"):
        state["commands"] = True
        for command in (_ws_entries, _ws_load, _ws_plan, _ws_save):
            websocket_api.async_register_command(hass, command)
    # without Home Assistant's frontend there is no page to show (the tests)
    if state.get("page") or "frontend" not in hass.config.components:
        return
    state["page"] = True
    from homeassistant.components import panel_custom
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.loader import async_get_integration

    script = Path(__file__).parent / "frontend" / "editor.js"
    if not state.get("script"):
        state["script"] = True
        await hass.http.async_register_static_paths(
            [StaticPathConfig(_STATIC_URL, str(script), cache_headers=False)]
        )
    integration = await async_get_integration(hass, DOMAIN)
    # a changed script gets another address, so no browser shows the old one
    changed = await hass.async_add_executor_job(lambda: int(script.stat().st_mtime))
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title="EPSNET",
        sidebar_icon="mdi:tune-variant",
        module_url=f"{_STATIC_URL}?v={integration.version}-{changed}",
        require_admin=True,
        config={},
    )


@callback
def async_remove_editor(hass: HomeAssistant) -> None:
    """The last PLC is gone: the page leaves the sidebar."""
    state = hass.data.get(_SET_UP, {})
    if not state.get("page"):
        return
    from homeassistant.components import frontend

    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    state["page"] = False
