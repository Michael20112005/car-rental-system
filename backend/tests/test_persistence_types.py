from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from backend.app.persistence.types import CalendarDate, MinorUnits, UtcSeconds


@pytest.mark.parametrize("value", [True, 100.0, "100"])
def test_money_binder_rejects_numeric_lookalikes(value):
    with pytest.raises(TypeError, match="kopiykas"):
        MinorUnits().process_bind_param(value, None)


def test_date_binder_round_trips_a_calendar_date():
    calendar_date = CalendarDate()
    leap_day = date(2028, 2, 29)
    assert calendar_date.process_bind_param(leap_day, None) == "2028-02-29"
    assert calendar_date.process_result_value("2028-02-29", None) == leap_day
    with pytest.raises(TypeError, match="calendar date"):
        calendar_date.process_bind_param(datetime(2028, 2, 29, tzinfo=UTC), None)


def test_timestamp_binder_normalizes_offset_and_rejects_ambiguous_time():
    timestamp = UtcSeconds()
    local = datetime(2026, 5, 15, 12, tzinfo=timezone(timedelta(hours=3)))
    assert timestamp.process_bind_param(local, None) == "2026-05-15T09:00:00Z"
    assert timestamp.process_result_value("2026-05-15T09:00:00Z", None) == local.astimezone(UTC)
    for invalid in (local.replace(tzinfo=None), local.replace(microsecond=500)):
        with pytest.raises(ValueError, match="second precision"):
            timestamp.process_bind_param(invalid, None)
