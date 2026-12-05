from datetime import UTC, date, datetime, timedelta

from sqlalchemy import and_, or_, select

from ..domain.models import Car, CarStatus, Rental, RentalStatus, kyiv_date
from .errors import ApplicationError


def kyiv_today() -> date:
    return kyiv_date(datetime.now(UTC))


def validate_period(start: date | None, end: date | None, today: date) -> None:
    if start is None and end is None:
        return
    if start is None or end is None:
        missing = "startDate" if start is None else "endDate"
        raise ApplicationError("validation_error", "Потрібні обидві дати.", {missing: "Обов’язкове поле."})
    if start < today:
        raise ApplicationError("validation_error", "Початок прокату вже минув.", {"startDate": "Виберіть сьогодні або пізніше."})
    if not 1 <= (end - start).days <= 90:
        raise ApplicationError("validation_error", "Період має тривати від 1 до 90 днів.", {"endDate": "Перевірте тривалість."})


def active_rental_exists(car_id):
    return select(Rental.id).where(Rental.car_id == car_id, Rental.status == RentalStatus.ACTIVE).exists()


def live_confirmed(today: date):
    return and_(Rental.status == RentalStatus.CONFIRMED, Rental.planned_start_date >= today)


def confirmed_reservation_exists(car_id, today: date):
    return select(Rental.id).where(Rental.car_id == car_id, live_confirmed(today)).exists()


def calendar_conflict_exists(car_id, start: date, end: date, today: date, *, exclude_rental_id: int | None = None):
    active = Rental.status == RentalStatus.ACTIVE
    overlap = and_(Rental.planned_start_date < end, Rental.expected_return_date > start)
    blocked = or_(and_(active, Rental.expected_return_date < today),
                  and_(or_(active, live_confirmed(today)), overlap))
    statement = select(Rental.id).where(Rental.car_id == car_id, blocked)
    if exclude_rental_id is not None:
        statement = statement.where(Rental.id != exclude_rental_id)
    return statement.exists()


def availability_columns(today: date, start: date | None, end: date | None):
    occupied = active_rental_exists(Car.id)
    if start is None:
        available = ~occupied & ~calendar_conflict_exists(Car.id, today, today + timedelta(days=1), today)
    else:
        available = ~calendar_conflict_exists(Car.id, start, end, today)
    return ((Car.operational_status == CarStatus.READY) & available).label("available"), occupied.label("occupied")
