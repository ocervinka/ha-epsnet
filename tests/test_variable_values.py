"""Time, date and text variables: the PLC's memory and what an entity shows."""

from __future__ import annotations

from datetime import date, datetime, time
import struct
from zoneinfo import ZoneInfo

import pytest

from custom_components.epsnet.epsnet_udp import _decode_value, _encode_value
from custom_components.epsnet.models import EpsnetPoint
from custom_components.epsnet.variable_values import (
    calendar_date,
    calendar_date_seconds,
    date_time,
    date_time_seconds,
    duration_milliseconds,
    duration_seconds,
    time_of_day,
    time_of_day_milliseconds,
)

PRAGUE = ZoneInfo("Europe/Prague")


def _point(data_type: str, storage: str = "L") -> EpsnetPoint:
    return EpsnetPoint(
        key="v", name="v", register="R", storage=storage, address=100, bit=None,
        data_type=data_type, writable=True,
    )


def test_a_duration_is_a_count_of_milliseconds():
    raw = (1_200_000).to_bytes(4, "little")
    value = _decode_value(_point("TIME"), raw)
    assert value == 1_200_000
    assert duration_seconds(value) == 1200.0  # 20 minutes
    assert duration_milliseconds(1200.0) == 1_200_000
    assert _encode_value(_point("TIME"), duration_milliseconds(0.25)) == (250).to_bytes(4, "little")
    # a duration can be negative
    assert _decode_value(_point("TIME"), (-1500).to_bytes(4, "little", signed=True)) == -1500


@pytest.mark.parametrize(
    ("milliseconds", "expected"),
    [
        (0, time(0, 0)),
        (20 * 3600 * 1000, time(20, 0)),
        (86_399_999, time(23, 59, 59, 999000)),
        # more than a whole day is a duration
        (86_400_001, None),
        (-1, None),
    ],
)
def test_a_time_of_day_is_a_count_of_milliseconds_within_a_day(milliseconds, expected):
    assert time_of_day(milliseconds) == expected
    if expected is not None:
        assert time_of_day_milliseconds(expected) == milliseconds


def test_the_end_of_the_day_is_read_as_its_last_second():
    """24:00:00 is what PLC programs use for "to the end of the day"; a clock
    and Home Assistant have no such time."""
    assert time_of_day(86_400_000) == time(23, 59, 59)
    # written as set, unless the variable is said to mean the end of the day
    assert time_of_day_milliseconds(time(23, 59, 59)) == 86_399_000
    assert time_of_day_milliseconds(time(23, 59, 59), end_of_day=True) == 86_400_000
    assert time_of_day_milliseconds(time(23, 59, 58), end_of_day=True) == 86_398_000


def test_a_date_and_time_is_a_floating_point_count_of_seconds_in_local_time():
    # the eight bytes read as an integer, as another tool showed them
    raw = (4745317043363010000).to_bytes(8, "little")
    seconds = _decode_value(_point("DT", "D"), raw)
    assert date_time(seconds, PRAGUE) == datetime(2026, 11, 22, 11, 46, 57, tzinfo=PRAGUE)

    moment = datetime(2026, 11, 22, 11, 46, 57, tzinfo=PRAGUE)
    assert date_time_seconds(moment, PRAGUE) == 1795348017.0
    # set from another time zone: the PLC still gets its local time
    assert date_time_seconds(moment.astimezone(ZoneInfo("UTC")), PRAGUE) == 1795348017.0
    assert _encode_value(_point("DT", "D"), 1795348017.0) == struct.pack("<d", 1795348017.0)


def test_a_date_is_the_same_count_at_midnight():
    # a rounded reading: a third of a millisecond under midnight
    raw = (4743790125375290000).to_bytes(8, "little")
    seconds = _decode_value(_point("DATE", "D"), raw)
    assert seconds < 1431302400
    assert calendar_date(seconds) == date(2015, 5, 11)
    assert calendar_date_seconds(date(2015, 5, 11)) == pytest.approx(seconds, abs=1)
    assert calendar_date(calendar_date_seconds(date(1970, 1, 1))) == date(1970, 1, 1)


def test_values_that_are_no_date_show_nothing():
    assert calendar_date(float("nan")) is None
    assert date_time(float("inf"), PRAGUE) is None
    assert date_time(1e300, PRAGUE) is None
    assert duration_seconds(None) is None
    assert time_of_day(None) is None


def test_a_text_ends_at_its_first_zero_byte():
    point = _point("STRING[20]", "B")
    assert point.byte_size == 21
    raw = "Chyba čidla".encode("cp1250") + b"\x00" + b"old"
    raw += bytes(21 - len(raw))
    assert _decode_value(point, raw) == "Chyba čidla"
    assert _decode_value(point, bytes(21)) == ""
