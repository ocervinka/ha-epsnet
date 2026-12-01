"""The config file on disk and the copy of it that is applied.

The file lives in Home Assistant's config folder, where the user edits it.
What the integration runs on is the copy last applied, kept in Home
Assistant's own storage: a changed file does nothing until it is applied.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .config_edit import update_text
from .config_file import ConfigFile, ConfigFileError, dump_config, load_config
from .const import CONFIG_FILE_DIRECTORY, DOMAIN
from .file_catalog import first_config, import_map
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
    store = _store(hass, entry)
    applied = await store.async_load()
    map_crc = entries_crc(entries)
    if applied:
        path = _path(hass, applied["file"])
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


async def _async_follow_the_map(
    hass, store, applied: dict, path: Path, config: ConfigFile, layout, entries, map_crc: int
) -> ConfigFile:
    """The variable names were loaded again: the file takes them in.

    The variable lists, the program names and the command variables the
    patterns find (``import_map``), both in what is applied and in the file,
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


async def async_write_file(hass, entry, text: str) -> None:
    """Put ``text`` in place of the file."""
    applied = await _store(hass, entry).async_load()
    await hass.async_add_executor_job(_write, _path(hass, applied["file"]), text)


async def async_save_applied(hass, entry, text: str) -> None:
    """``text`` (read and checked by the caller) is what the entry runs on from now."""
    store = _store(hass, entry)
    applied = await store.async_load()
    await store.async_save({**applied, "text": text})


async def async_forget(hass, entry) -> None:
    """The entry is gone: drop the applied copy. The file stays."""
    await _store(hass, entry).async_remove()
