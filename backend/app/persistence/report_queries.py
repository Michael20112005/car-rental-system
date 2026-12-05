from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..domain.models import Car, FinancialTransaction, Rental, TransactionKind


DEPOSIT_KINDS = (TransactionKind.DEPOSIT_RECEIVED, TransactionKind.DEPOSIT_REFUNDED, TransactionKind.DEPOSIT_APPLIED)


def report_cars(db: Session, car_id: int | None) -> list[Car]:
    statement = select(Car).order_by(Car.id)
    if car_id is not None:
        statement = statement.where(Car.id == car_id)
    return list(db.scalars(statement))


def physical_intervals(db: Session, start: datetime, cutoff: datetime, as_of: datetime, car_id: int | None):
    overlaps_period = and_(Rental.issued_at < cutoff, or_(Rental.returned_at.is_(None), Rental.returned_at > start))
    currently_occupied = and_(Rental.issued_at <= as_of, or_(Rental.returned_at.is_(None), Rental.returned_at > as_of))
    statement = select(Rental.car_id, Rental.issued_at, Rental.returned_at).where(or_(overlaps_period, currently_occupied))
    if car_id is not None:
        statement = statement.where(Rental.car_id == car_id)
    return db.execute(statement)


def finance_entries(db: Session, start: datetime, end: datetime, as_of: datetime, car_id: int | None):
    statement = select(Rental.car_id, FinancialTransaction.kind, FinancialTransaction.amount_minor,
                       FinancialTransaction.posted_at).join(Rental, Rental.id == FinancialTransaction.rental_id).where(
        FinancialTransaction.posted_at < end, FinancialTransaction.posted_at <= as_of,
        or_(FinancialTransaction.posted_at >= start, FinancialTransaction.kind.in_(DEPOSIT_KINDS)),
    )
    if car_id is not None:
        statement = statement.where(Rental.car_id == car_id)
    return db.execute(statement.execution_options(yield_per=1000))
