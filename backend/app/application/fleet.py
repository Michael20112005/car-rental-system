from datetime import UTC, date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..domain.models import Car, CarStatus, User, UserRole
from .access import MAX_SQLITE_ID, require_admin
from .availability import (active_rental_exists, availability_columns, confirmed_reservation_exists, kyiv_today,
                           validate_period)
from .errors import ApplicationError


def can_see_internal_fields(actor: User | None) -> bool:
    return actor is not None and actor.is_active and actor.role == UserRole.ADMIN


def list_cars(session: Session, actor: User | None, filters: dict):
    today = kyiv_today()
    start, end = filters.get("startDate"), filters.get("endDate")
    validate_period(start, end, today)
    admin = can_see_internal_fields(actor)
    predicates = [] if admin else [Car.operational_status != CarStatus.ARCHIVED]
    if "operationalStatus" in filters:
        if not admin:
            raise ApplicationError("forbidden", "Фільтр службового стану доступний лише адміністратору.")
        predicates.append(Car.operational_status == filters["operationalStatus"])
    for param, field in (("brand", Car.brand), ("carType", Car.car_type)):
        if param in filters:
            predicates.append(func.casefold(field) == filters[param].casefold())
    if "modelYear" in filters:
        validate_year(filters["modelYear"], today.year)
        predicates.append(Car.model_year == filters["modelYear"])

    page, page_size = filters.get("page", 1), filters.get("pageSize", 20)
    total = session.scalar(select(func.count()).select_from(Car).where(*predicates))
    rows = session.execute(select(Car, *availability_columns(today, start, end)).where(*predicates)
                           .order_by(Car.id).offset((page - 1) * page_size).limit(page_size)).all()
    return rows, page, page_size, total


def car_details(session: Session, actor: User | None, car_id: int, filters: dict, *, today: date | None = None):
    today = today if today is not None else kyiv_today()
    start, end = filters.get("startDate"), filters.get("endDate")
    validate_period(start, end, today)
    statement = select(Car, *availability_columns(today, start, end)).where(Car.id == car_id)
    if not can_see_internal_fields(actor):
        statement = statement.where(Car.operational_status != CarStatus.ARCHIVED)
    row = session.execute(statement).one_or_none() if 0 < car_id <= MAX_SQLITE_ID else None
    if row is None:
        raise ApplicationError("not_found", "Автомобіль не знайдено.")
    return row


def validate_year(year: int, current_year: int) -> None:
    if not 1900 <= year <= current_year:
        raise ApplicationError("validation_error", "Некоректний рік випуску.",
                               {"modelYear": f"Вкажіть рік від 1900 до {current_year}."})


def ensure_unique_inventory_code(session: Session, code: str, exclude_id: int | None = None) -> None:
    statement = select(Car.id).where(Car.inventory_code == code)
    if exclude_id is not None:
        statement = statement.where(Car.id != exclude_id)
    if session.scalar(statement) is not None:
        raise ApplicationError("inventory_code_conflict", "Інвентарний код уже використовується.")


def create_car(session: Session, actor: User | None, values: dict) -> Car:
    require_admin(actor)
    validate_year(values["model_year"], kyiv_today().year)
    ensure_unique_inventory_code(session, values["inventory_code"])
    car = Car(**values, created_at=datetime.now(UTC).replace(microsecond=0))
    session.add(car)
    session.flush()
    return car


def update_car(session: Session, actor: User | None, car_id: int, values: dict) -> Car:
    require_admin(actor)
    car = session.get(Car, car_id) if 0 < car_id <= MAX_SQLITE_ID else None
    if car is None:
        raise ApplicationError("not_found", "Автомобіль не знайдено.")
    today = kyiv_today()
    if "model_year" in values:
        validate_year(values["model_year"], today.year)
    if "inventory_code" in values:
        ensure_unique_inventory_code(session, values["inventory_code"], car_id)

    new_status = values.get("operational_status", car.operational_status)
    if new_status != car.operational_status:
        if car.operational_status == CarStatus.ARCHIVED:
            raise ApplicationError("car_state_conflict", "Архівний стан є остаточним.")
        if new_status in {CarStatus.MAINTENANCE, CarStatus.ARCHIVED} and session.scalar(
            select(active_rental_exists(car_id))
        ):
            raise ApplicationError("car_state_conflict", "Автомобіль зараз видано клієнту.")
        if new_status == CarStatus.ARCHIVED:
            if session.scalar(select(confirmed_reservation_exists(car_id, today))):
                raise ApplicationError("car_state_conflict", "Автомобіль має чинне бронювання.")
            car.archived_at = datetime.now(UTC).replace(microsecond=0)

    for name, value in values.items():
        setattr(car, name, value)
    session.flush()
    return car
