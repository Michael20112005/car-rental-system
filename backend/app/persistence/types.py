from datetime import UTC, date, datetime

from sqlalchemy import Integer, Text
from sqlalchemy.types import TypeDecorator


class MinorUnits(TypeDecorator[int]):
    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if type(value) is not int:
            raise TypeError("Money must be an integer number of kopiykas")
        return value


class CalendarDate(TypeDecorator[date]):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if type(value) is not date:
            raise TypeError("A calendar date is required")
        return value.isoformat()

    def process_result_value(self, value, dialect):
        return date.fromisoformat(value)


class UtcSeconds(TypeDecorator[datetime]):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if not isinstance(value, datetime) or value.utcoffset() is None or value.microsecond:
            raise ValueError("A timezone-aware datetime with second precision is required")
        return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")

    def process_result_value(self, value, dialect):
        return datetime.fromisoformat(value) if value is not None else None
