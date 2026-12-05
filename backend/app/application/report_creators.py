from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from ..domain.models import kyiv_date
from ..persistence.report_queries import report_cars
from ..persistence.transactions import Database
from . import access
from .errors import ApplicationError
from .rental_facade import utc_now
from .reports import FinanceReport, OccupancyReport, Report, ReportPeriod


class ReportCreator(ABC):
    def __init__(self, database: Database, clock: Callable[[], datetime] = utc_now):
        self.database = database
        self.clock = clock

    def generate(self, user_id: int, filters: dict) -> dict:
        with self.database.transaction() as db:
            access.require_admin(access.current_user(db, user_id))
            as_of = self.clock().astimezone(UTC).replace(microsecond=0)
            start, end = filters.get("from"), filters.get("to")
            period = report_period(start, end, as_of)
            car_id = filters.get("carId")
            cars = report_cars(db, car_id)
            if car_id is not None and not cars:
                raise ApplicationError("not_found", "Автомобіль не знайдено.")
            report = self.create_report()
            return {"from": start.isoformat(), "to": end.isoformat(),
                    "asOf": as_of.isoformat(timespec="seconds").replace("+00:00", "Z")} | report.build(db, period, cars, car_id)

    @abstractmethod
    def create_report(self) -> Report: ...


class OccupancyReportCreator(ReportCreator):
    def create_report(self) -> Report:
        return OccupancyReport()


class FinanceReportCreator(ReportCreator):
    def create_report(self) -> Report:
        return FinanceReport()


def report_period(start: date | None, end: date | None, as_of: datetime) -> ReportPeriod:
    if start is None or end is None:
        fields = {name: "Обов’язковий параметр." for name, value in (("from", start), ("to", end)) if value is None}
        raise ApplicationError("validation_error", "Вкажіть межі звіту.", fields)
    if start > kyiv_date(as_of):
        raise ApplicationError("validation_error", "Початок звіту не може бути в майбутньому.",
                               {"from": "Оберіть сьогоднішню або минулу дату."})
    if not 1 <= (end - start).days <= 366:
        raise ApplicationError("validation_error", "Звітний період має тривати від 1 до 366 днів.",
                               {"to": "Перевірте тривалість періоду."})
    timezone = ZoneInfo("Europe/Kyiv")
    try:
        start_utc = datetime.combine(start, time.min, timezone).astimezone(UTC)
        end_utc = datetime.combine(end, time.min, timezone).astimezone(UTC)
    except OverflowError:
        raise ApplicationError("validation_error", "Межі звіту виходять за підтримуваний діапазон дат.") from None
    return ReportPeriod(start_utc, end_utc, as_of)
