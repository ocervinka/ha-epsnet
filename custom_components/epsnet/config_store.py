"""The config file on disk and the copy of it that is applied.

The file lives in Home Assistant's config folder, where the user edits it.
What the integration runs on is the copy last applied, kept in Home
Assistant's own storage: a changed file does nothing until it is applied.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from pathlib import Path

from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .config_edit import Change, apply_changes, update_text
from .config_file import (
    VERSION,
    ConfigFile,
    ConfigFileError,
    dump_config,
    load_config,
    migrate_text,
)
from .const import CONFIG_FILE_DIRECTORY, DOMAIN
from .file_catalog import first_config, import_map, link_used
from .map_sources import entries_crc
from .models import PubEntry
from .program_layout import ProgramIoLayout

LOGGER = logging.getLogger(__name__)
_STORE_VERSION = 1


@dataclass(frozen=True, slots=True)
class ResolvedConfig:
    config: ConfigFile
    # the file's path; None while there is no file yet (the PLC program's
    # layout could not be read, so the modules are not known)
    path: Path | None
    # the file was written just now, for a PLC that had none
    created: bool = False


def _store(hass, entry) -> Store:
    return Store(hass, _STORE_VERSION, f"{DOMAIN}.{entry.entry_id}.config_file")


def _lock(hass, entry) -> asyncio.Lock:
    """One at a time reads and writes an entry's file and applied copy."""
    return hass.data.setdefault(f"{DOMAIN}_config_locks", {}).setdefault(
        entry.entry_id, asyncio.Lock()
    )


def _path(hass, file_name: str) -> Path:
    return Path(hass.config.path(CONFIG_FILE_DIRECTORY, file_name))


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


async def async_applied_path(hass, entry) -> Path | None:
    """Where this entry's file is; None when it has none yet."""
    applied = await _store(hass, entry).async_load()
    return _path(hass, applied["file"]) if applied else None


async def async_resolve_config(
    hass, entry, layout: ProgramIoLayout | None, entries: tuple[PubEntry, ...]
) -> ResolvedConfig:
    """The config this entry runs on; the first file is written when there is none."""
    async with _lock(hass, entry):
        return await _async_resolve_config(hass, entry, layout, entries)


async def _async_resolve_config(hass, entry, layout, entries) -> ResolvedConfig:
    store = _store(hass, entry)
    applied = await store.async_load()
    map_crc = entries_crc(entries)
    if applied:
        path = _path(hass, applied["file"])
        applied = await _async_migrate(hass, store, applied, path)
        try:
            config = load_config(applied["text"])
        except ConfigFileError as err:
            raise ConfigEntryError(
                f"The config last applied can no longer be read ({err}); "
                "correct the file and apply it"
            ) from err
        if applied.get("map_crc") != map_crc and layout is not None and not layout.error:
            config = await _async_follow_the_map(
                hass, store, applied, path, config, layout, entries, map_crc
            )
        return ResolvedConfig(config, path)
    if layout is None or layout.error:
        LOGGER.warning(
            "%s: the PLC program's layout was not read, so the modules are not known "
            "and the config file is not written yet",
            entry.title,
        )
        return ResolvedConfig(first_config(layout, entries, hass.config.language), None)

    stem = slugify(entry.title) or entry.entry_id
    config: ConfigFile | None = None
    for number in range(1, 100):
        file_name = f"{stem}.yaml" if number == 1 else f"{stem}_{number}.yaml"
        path = _path(hass, file_name)
        text = await hass.async_add_executor_job(_read, path)
        if text is None:
            break
        try:
            # a file kept from an earlier setup of this PLC: its names stay
            config = load_config(text)
            if (migrated := migrate_text(text)) != text:
                text = migrated
                await hass.async_add_executor_job(_write, path, text)
            break
        except ConfigFileError as err:
            LOGGER.warning("%s is left as it is, it has errors: %s", path, err)
    created = config is None
    if config is None:
        config = first_config(layout, entries, hass.config.language)
        text = dump_config(config)
        await hass.async_add_executor_job(_write, path, text)
        LOGGER.info("%s: config file written to %s", entry.title, path)
    await store.async_save({"file": file_name, "text": text, "map_crc": map_crc})
    return ResolvedConfig(config, path, created)


def _migrated(text: str) -> str:
    """A text of an earlier version as this one; the press counters buttons use are linked.

    Raises ConfigFileError when it cannot be read.
    """
    text = migrate_text(text)
    config = load_config(text)
    linked = link_used(config)
    return text if linked == config else update_text(text, linked)


async def _async_migrate(hass, store, applied: dict, path: Path) -> dict:
    """A file of an earlier version becomes this one: in what is applied and on disk.

    The renamed words and the version change, and the variables an input or
    output uses move to ``linked``; the file keeps its comments and any edits
    not applied yet.
    """
    if migrate_text(applied["text"]) == applied["text"]:
        return applied
    try:
        text = await hass.async_add_executor_job(_migrated, applied["text"])
    except ConfigFileError:
        text = migrate_text(applied["text"])  # the caller reports the problem
    on_disk = await hass.async_add_executor_job(_read, path)
    if on_disk is not None and migrate_text(on_disk) != on_disk:
        try:
            migrated = await hass.async_add_executor_job(_migrated, on_disk)
        except ConfigFileError:
            # a half-finished edit: the keys at least, the rest when it is applied
            migrated = migrate_text(on_disk)
        await hass.async_add_executor_job(_write, path, migrated)
        LOGGER.info("%s: updated to version %d of the config file", path, VERSION)
    applied = {**applied, "text": text}
    await store.async_save(applied)
    return applied


async def _async_follow_the_map(
    hass, store, applied: dict, path: Path, config: ConfigFile, layout, entries, map_crc: int
) -> ConfigFile:
    """The variable names were loaded again: the file takes them in.

    The variable lists, each input's and output's variable and the command
    variables the patterns find (``import_map``), both in what is applied and in the file,
    whose other parts stay as the user has them, applied or not.
    """
    config = import_map(config, layout, entries)
    text = update_text(applied["text"], config)
    on_disk = await hass.async_add_executor_job(_read, path)
    if on_disk is None or on_disk == applied["text"]:
        await hass.async_add_executor_job(_write, path, text)
    else:
        try:
            edited = import_map(load_config(on_disk), layout, entries)
        except ConfigFileError as err:
            LOGGER.warning(
                "%s has errors, so its variable lists were not updated (%s); "
                "they are once it is corrected and the names are loaded again",
                path,
                err,
            )
        else:
            await hass.async_add_executor_job(
                _write, path, update_text(on_disk, edited)
            )
    await store.async_save({**applied, "text": text, "map_crc": map_crc})
    return config


async def async_read_file(hass, entry) -> tuple[str, str] | None:
    """(the file's text now, the text that is applied); None without a file.

    A file that is gone reads as an empty text, which the reader refuses.
    """
    applied = await _store(hass, entry).async_load()
    if not applied:
        return None
    text = await hass.async_add_executor_job(_read, _path(hass, applied["file"]))
    return text or "", applied["text"]


async def async_file_state(hass, entry) -> tuple[str, str, str, int] | None:
    """(file name, the file's text now, the text applied, changes made in Home
    Assistant that wait for a file that reads); None without a file."""
    applied = await _store(hass, entry).async_load()
    if not applied:
        return None
    text = await hass.async_add_executor_job(_read, _path(hass, applied["file"]))
    return applied["file"], text or "", applied["text"], len(applied.get("pending", ()))


async def async_write_file(hass, entry, text: str) -> None:
    """Put ``text`` in place of the file."""
    async with _lock(hass, entry):
        applied = await _store(hass, entry).async_load()
        await hass.async_add_executor_job(_write, _path(hass, applied["file"]), text)


async def async_save_applied(hass, entry, text: str) -> None:
    """``text`` (read and checked by the caller) is what the entry runs on from now."""
    async with _lock(hass, entry):
        store = _store(hass, entry)
        applied = await store.async_load()
        await store.async_save({**applied, "text": text})


async def async_record_changes(hass, entry, changes) -> None:
    """Names and ``enabled`` changed in Home Assistant go into the config.

    Into the copy that is applied at once. Into the file too, whose other
    parts stay as they are, applied or not; while the file cannot be read (a
    half-finished edit) the changes wait, and are written once it reads again.
    """
    if not changes:
        return
    async with _lock(hass, entry):
        await _async_record_changes(hass, entry, changes)


async def _async_record_changes(hass, entry, changes) -> None:
    store = _store(hass, entry)
    applied = await store.async_load()
    if not applied:
        return
    waiting = [
        *applied.get("pending", ()),
        *(
            {"module": c.module, "key": c.key, "field": c.field, "value": c.value}
            for c in changes
        ),
    ]
    # reading and editing the text of a whole house takes a moment: not in the event loop
    text = await hass.async_add_executor_job(_with_changes, applied["text"], changes)
    path = _path(hass, applied["file"])
    if not applied.get("pending") and await hass.async_add_executor_job(_read, path) == applied["text"]:
        # the usual case, the file is what is applied: it takes the same text
        await hass.async_add_executor_job(_write, path, text)
        waiting = []
    await store.async_save({**applied, "text": text, "pending": waiting})
    await _async_write_pending(hass, entry)


def _with_changes(text: str, changes) -> str:
    """``text`` with the changes made. Raises ConfigFileError when it cannot be read."""
    return update_text(text, apply_changes(load_config(text), changes))


async def async_write_pending(hass, entry) -> None:
    """Write into the file what was changed in Home Assistant while it could not be read."""
    async with _lock(hass, entry):
        await _async_write_pending(hass, entry)


async def _async_write_pending(hass, entry) -> None:
    store = _store(hass, entry)
    applied = await store.async_load()
    if not applied or not applied.get("pending"):
        return
    path = _path(hass, applied["file"])
    on_disk = await hass.async_add_executor_job(_read, path)
    changes = [Change(**item) for item in applied["pending"]]
    try:
        text = await hass.async_add_executor_job(_with_changes, on_disk or "", changes)
    except ConfigFileError as err:
        LOGGER.warning(
            "%s cannot be read (%s); %d change(s) made in Home Assistant are kept "
            "and written into it once it reads again",
            path,
            err,
            len(applied["pending"]),
        )
        return
    if text != on_disk:
        await hass.async_add_executor_job(_write, path, text)
    await store.async_save({**applied, "pending": []})


async def async_forget(hass, entry) -> None:
    """The entry is gone: drop the applied copy. The file stays."""
    await _store(hass, entry).async_remove()
