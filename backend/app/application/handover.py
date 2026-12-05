from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.models import CarStatus, Penalty, Rental, ReturnCondition, UserRole, kyiv_date
from ..domain.penalties import PenaltyPolicy
from .availability import active_rental_exists, calendar_conflict_exists
from .errors import ApplicationError
from .settlement import SettlementService


def booking_problem(db: Session, rental: Rental, today: date) -> ApplicationError | None:
    if rental.planned_start_date < today:
        return ApplicationError("pickup_missed", "Запланована дата видачі вже минула.")
    if not rental.customer.user.is_active or rental.customer.user.role != UserRole.CUSTOMER:
        return ApplicationError("customer_inactive", "Обліковий запис клієнта неактивний.")
    if rental.car.operational_status != CarStatus.READY:
        return ApplicationError("car_unavailable", "Автомобіль не готовий до прокату.")
    if db.scalar(select(calendar_conflict_exists(rental.car_id, rental.planned_start_date,
                                                rental.expected_return_date, today, exclude_rental_id=rental.id))):
        return ApplicationError("period_conflict", "Запланований період конфліктує з іншою угодою.")
    return None


def pickup_problem(db: Session, rental: Rental, today: date) -> ApplicationError | None:
    problem = booking_problem(db, rental, today)
    if problem:
        return problem
    if rental.planned_start_date != today:
        return ApplicationError("pickup_not_today", "Видача можлива лише в запланований день.")
    if db.scalar(select(active_rental_exists(rental.car_id))):
        return ApplicationError("car_unavailable", "Попередній клієнт ще не повернув автомобіль.")
    return None


class HandoverService:
    def __init__(self, settlement: SettlementService, penalty_policy: PenaltyPolicy):
        self.settlement = settlement
        self.penalty_policy = penalty_policy

    def issue(self, db: Session, rental: Rental, actor_id: int, now: datetime,
              condition_note: str, deposit_received: bool) -> None:
        problem = pickup_problem(db, rental, kyiv_date(now))
        if problem:
            raise problem
        self.settlement.record_deposit(db, rental, actor_id, now, deposit_received)
        rental.issue(now, condition_note)

    def record_return(self, db: Session, rental: Rental, now: datetime,
                      condition: ReturnCondition, condition_note: str | None) -> None:
        rental.record_return(now, condition, condition_note)
        penalty = self.penalty_policy.assess(rental.acquisition_cost_minor_snapshot, condition)
        if penalty:
            db.add(Penalty(rental_id=rental.id, amount_minor=penalty, policy_version=self.penalty_policy.version))
        if condition != ReturnCondition.GOOD:
            rental.car.operational_status = CarStatus.MAINTENANCE
