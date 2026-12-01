"""Changes to a config file's text that leave the rest as the user wrote it.

The integration changes single keys of a file outside of an apply (what the
import of variable names finds, later what the user changes in Home
Assistant). The file is the user's: comments, order and layout stay. An edit
is made in the text, line by line, and then checked: the changed text must
read as exactly the config that was wanted. When it does not (a layout these
edits cannot handle), the whole file is written anew instead.
"""

from __future__ import annotations

import yaml

from .config_file import (
    ConfigFile,
    ConfigFileError,
    _scalar,
    dump_config,
    load_config,
    module_lines,
    replace_variable_lists,
)

# keys of a module and of an input or output the integration may set
_MODULE_KEYS = ("name", "cib_address", "program_name")
_CHANNEL_KEYS = ("name", "program_name", "as", "control", "commands")
_ATTRIBUTES = {"as": "shown_as"}


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _block_end(lines: list[str], start: int, indent: int) -> int:
    """The line after the last one of the key that starts at ``start``."""
    end = start + 1
    last = end
    while end < len(lines):
        stripped = lines[end].strip()
        if stripped and not stripped.startswith("#"):
            if _indent(lines[end]) <= indent:
                break
            last = end + 1
        end += 1
    return last


def _render(key: str, value: object, indent: int) -> list[str]:
    pad = " " * indent
    if isinstance(value, dict):
        return [f"{pad}{key}:"] + [
            f"{pad}  {name}: {_scalar(item)}" for name, item in value.items()
        ]
    return [f"{pad}{key}: {_scalar(value)}"]


def _child(node: yaml.Node, key: str) -> yaml.Node | None:
    if not isinstance(node, yaml.MappingNode):
        return None
    for key_node, value_node in node.value:
        if isinstance(key_node, yaml.ScalarNode) and key_node.value == key:
            return value_node
    return None


def _module_node(root: yaml.Node, module_id: str) -> yaml.Node | None:
    modules = _child(root, "modules")
    if not isinstance(modules, yaml.SequenceNode):
        return None
    for item in modules.value:
        found = _child(item, "id")
        if isinstance(found, yaml.ScalarNode) and found.value == module_id:
            return item
    return None


def _operations(
    lines: list[str], node: yaml.Node | None, changes: dict[str, object]
) -> list[tuple[int, int, list[str]]] | None:
    """(first line, line after the last, new lines) for each key to change in
    the mapping ``node``; None when it is not written as plain lines."""
    if not isinstance(node, yaml.MappingNode) or node.flow_style or not node.value:
        return None
    places: dict[str, tuple[int, int]] = {}
    indent = node.value[0][0].start_mark.column
    for key_node, _value in node.value:
        if not isinstance(key_node, yaml.ScalarNode) or key_node.start_mark.column != indent:
            return None
        line = key_node.start_mark.line
        text = lines[line]
        # the first key of a list item sits behind its dash
        if not text[indent:].startswith(key_node.value) or text[:indent].strip() not in ("", "-"):
            return None
        places[key_node.value] = (line, _block_end(lines, line, indent))
    anchor = places.get("name") or places[node.value[0][0].value]
    operations = []
    for key, value in changes.items():
        new = [] if value is None else _render(key, value, indent)
        if key in places:
            start, end = places[key]
            if lines[start][:indent].strip():
                return None  # the key behind the dash of a list item: left alone
            operations.append((start, end, new))
        elif new:
            operations.append((anchor[1], anchor[1], new))
    return operations


def _key_changes(old: object, new: object, keys: tuple[str, ...]) -> dict[str, object]:
    changes: dict[str, object] = {}
    for key in keys:
        attribute = _ATTRIBUTES.get(key, key)
        before, after = getattr(old, attribute), getattr(new, attribute)
        if before != after:
            changes[key] = (after or None) if not isinstance(after, dict) else (dict(after) or None)
    return changes


def update_text(text: str, new: ConfigFile) -> str:
    """``text`` changed so that it reads as ``new``.

    Handles what the integration changes by itself: names, the program names, what a
    relay is shown as, an output's control and command variables, and the
    three variable lists.
    Anything else that differs, or a layout the edits cannot follow, gives the
    file written anew as a whole.
    """
    try:
        old = load_config(text)
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except (ConfigFileError, yaml.YAMLError):
        return dump_config(new)
    lines = text.split("\n")
    operations: list[tuple[int, int, list[str]]] = []
    old_modules = {module.id: module for module in old.modules}
    appended: list[str] = []
    for module in new.modules:
        before = old_modules.get(module.id)
        if before is None:
            # a module new in the file goes after the last one that is there
            appended.extend(module_lines(module))
            continue
        node = _module_node(root, module.id)
        targets = [(node, _key_changes(before, module, _MODULE_KEYS))]
        channels = _child(node, "channels") if node is not None else None
        for key, channel in module.channels.items():
            if key not in before.channels:
                return dump_config(new)
            targets.append(
                (
                    _child(channels, key) if channels is not None else None,
                    _key_changes(before.channels[key], channel, _CHANNEL_KEYS),
                )
            )
        for target, changes in targets:
            if not changes:
                continue
            found = _operations(lines, target, changes)
            if found is None:
                return dump_config(new)
            operations.extend(found)
    if appended:
        modules = _child(root, "modules")
        if not isinstance(modules, yaml.SequenceNode) or modules.flow_style or not modules.value:
            return dump_config(new)
        last = modules.value[-1]
        end = _block_end(lines, last.start_mark.line, last.start_mark.column - 2)
        operations.append((end, end, appended))
    # from the end, so the lines before keep their numbers; of two at one
    # place the later one goes in first and ends up below
    for start, end, replacement in sorted(
        reversed(operations), key=lambda operation: operation[0], reverse=True
    ):
        lines[start:end] = replacement
    result = replace_variable_lists("\n".join(lines), new)
    try:
        if load_config(result) == new:
            return result
    except ConfigFileError:
        pass
    return dump_config(new)
