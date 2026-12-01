"""Time, date and text variables: what the PLC stores and what an entity shows.

The PLC keeps a duration (TIME) and a time of day (TOD) as a count of
milliseconds, and a date (DATE) and a date with time (DT) as a floating-point
count of seconds since 1970-01-01 in its own local time, with no time zone.

Nothing in the PLC tells whether a TIME is a duration (a run-on time) or a time
of day (a schedule), so a TIME variable gets an entity of each kind and the
user enables the one that fits.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, tzinfo
import math

# What an entity of a variable shows (``EntitySpec.variable_kind``).
DURATION = "duration"
TIME_OF_DAY = "time_of_day"
DATE = "date"
DATE_TIME = "date_time"
TEXT = "text"

# The kinds each data type is offered as.
KINDS_BY_DATA_TYPE = {
    "TIME": (DURATION, TIME_OF_DAY),
    "TOD": (TIME_OF_DAY,),
    "TIME_OF_DAY": (TIME_OF_DAY,),
    "DATE": (DATE,),
    "DT": (DATE_TIME,),
    "DATE_AND_TIME": (DATE_TIME,),
}

_DAY_MS = 24 * 60 * 60 * 1000
_EPOCH = datetime(1970, 1, 1)
# seconds: what a duration can hold (a signed 32-bit count of milliseconds)
DURATION_RANGE = (-(2**31) / 1000, (2**31 - 1) / 1000)


def duration_seconds(milliseconds) -> float | None:
    if isinstance(milliseconds, bool) or not isinstance(milliseconds, int):
        return None
    return milliseconds / 1000


def duration_milliseconds(seconds: float) -> int:
    return round(seconds * 1000)


END_OF_DAY = time(23, 59, 59)


def time_of_day(milliseconds) -> time | None:
    """The time of day, or None when the value is none (negative, more than 24 h).

    24:00:00, which PLC programs use for "to the end of the day", is no time
    of day a clock or Home Assistant knows: it is read as 23:59:59.
    """
    if isinstance(milliseconds, bool) or not isinstance(milliseconds, int):
        return None
    if milliseconds == _DAY_MS:
        return END_OF_DAY
    if not 0 <= milliseconds < _DAY_MS:
        return None
    seconds, ms = divmod(milliseconds, 1000)
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return time(hour, minute, second, ms * 1000)


def time_of_day_milliseconds(value: time, *, end_of_day: bool = False) -> int:
    """Milliseconds since midnight. With ``end_of_day`` 23:59:59 is 24:00:00."""
    if end_of_day and value.replace(microsecond=0) == END_OF_DAY:
        return _DAY_MS
    return (
        (value.hour * 60 + value.minute) * 60 + value.second
    ) * 1000 + value.microsecond // 1000


def _moment(seconds) -> datetime | None:
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        return None
    if not math.isfinite(seconds):
        return None
    try:
        # to the whole second: a count a hair under midnight is that midnight
        return _EPOCH + timedelta(seconds=round(seconds))
    except OverflowError:
        return None


def calendar_date(seconds) -> date | None:
    moment = _moment(seconds)
    return moment.date() if moment is not None else None


def calendar_date_seconds(value: date) -> float:
    return float((value - _EPOCH.date()).days * 86400)


def date_time(seconds, zone: tzinfo) -> datetime | None:
    """The PLC's local date and time, taken as a time of ``zone``."""
    moment = _moment(seconds)
    if moment is None:
        return None
    return moment.replace(tzinfo=zone)


def date_time_seconds(value: datetime, zone: tzinfo) -> float:
    local = value.astimezone(zone).replace(tzinfo=None)
    return (local - _EPOCH).total_seconds()
