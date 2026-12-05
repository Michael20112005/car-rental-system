from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..domain.models import Customer, Rental, RentalAction, RentalStatus, User, UserRole
from ..domain.money import MAX_MONEY_MINOR
from .access import MAX_SQLITE_ID, require_active
from .errors import ApplicationError
from .handover import booking_problem, pickup_problem


def customer_profile(db: Session, actor: User) -> Customer:
    if actor.role != UserRole.CUSTOMER:
        raise ApplicationError("forbidden", "Створювати запити може лише клієнт.")
    profile = db.scalar(select(Customer).where(Customer.user_id == actor.id))
    if profile is None:
        raise ApplicationError("forbidden", "Для прокату потрібен профіль клієнта.")
    return profile


def rental_for_actor(db: Session, actor: User | None, rental_id: int) -> Rental:
    actor = require_active(actor)
    rental = db.get(Rental, rental_id) if 0 < rental_id <= MAX_SQLITE_ID else None
    if rental is None or (actor.role != UserRole.ADMIN and rental.customer.user_id != actor.id):
        raise ApplicationError("not_found", "Угоду не знайдено.")
    return rental


def list_rentals(db: Session, actor: User | None, filters: dict):
    actor = require_active(actor)
    predicates = []
    if actor.role != UserRole.ADMIN:
        if "customerId" in filters or "carId" in filters:
            raise ApplicationError("forbidden", "Ці фільтри доступні лише адміністратору.")
        own_profile = select(Customer.id).where(Customer.user_id == actor.id).scalar_subquery()
        predicates.append(Rental.customer_id == own_profile)

    for param, column in (("status", Rental.status), ("customerId", Rental.customer_id), ("carId", Rental.car_id)):
        if param in filters:
            predicates.append(column == filters[param])
    page, page_size = filters.get("page", 1), filters.get("pageSize", 20)
    total = db.scalar(select(func.count()).select_from(Rental).where(*predicates))
    rentals = db.scalars(select(Rental).options(joinedload(Rental.car)).where(*predicates)
                         .order_by(Rental.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return rentals, page, page_size, total


def actions_and_warnings(db: Session, actor: User, rental: Rental, today: date) -> tuple[list[str], list[dict]]:
    actions = rental.state.actions
    warning = None
    if rental.status == RentalStatus.REQUESTED:
        warning = booking_problem(db, rental, today)
    if rental.status == RentalStatus.CONFIRMED:
        warning = pickup_problem(db, rental, today)
        if warning is not None and warning.code == "pickup_not_today":
            # A valid future reservation is not a warning.
            return ["cancel"], []
    if rental.status == RentalStatus.ACTIVE and rental.overdue_days(today):
        warning = ApplicationError("rental_overdue", "Автомобіль прострочено.")
    if rental.status == RentalStatus.RETURNED and rental.daily_rate_minor * rental.billable_days() > MAX_MONEY_MINOR:
        warning = ApplicationError("amount_limit", "Остаточна плата перевищує технічну межу.")
    if warning and warning.code != "rental_overdue":
        actions = tuple(action for action in actions if action == RentalAction.CANCEL)
    if actor.role != UserRole.ADMIN:
        actions = tuple(action for action in actions if action == RentalAction.CANCEL)
    warnings = [{"code": warning.code, "message": str(warning)}] if warning else []
    return [action.value.lower() for action in actions], warnings
