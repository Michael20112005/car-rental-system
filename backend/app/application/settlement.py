from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from ..domain.models import FinancialTransaction, Rental, ReturnCondition, TransactionKind
from ..domain.money import MAX_MONEY_MINOR
from .errors import ApplicationError


@dataclass(frozen=True)
class Settlement:
    billable_days: int
    rental_payment_minor: int
    penalty_minor: int
    applied_minor: int
    refund_minor: int
    penalty_cash_minor: int


def payment_index(rental: Rental) -> dict[TransactionKind, FinancialTransaction]:
    return {payment.kind: payment for payment in rental.financial_transactions}


def paid_minor(payments: dict[TransactionKind, FinancialTransaction], kind: TransactionKind) -> int:
    payment = payments.get(kind)
    return payment.amount_minor if payment else 0


class SettlementService:
    def record_deposit(self, db: Session, rental: Rental, actor_id: int, now: datetime, confirmed: bool) -> None:
        if not confirmed:
            raise ApplicationError("payment_confirmation_required", "Підтвердьте отримання повної застави.",
                                   {"depositReceived": "Потрібне підтвердження."})
        if rental.financial_transactions:
            raise ApplicationError("financial_conflict", "Для угоди вже є фінансові записи.")
        self.record(db, rental, actor_id, now, TransactionKind.DEPOSIT_RECEIVED, rental.deposit_due_minor)

    def calculate(self, rental: Rental, payments: dict[TransactionKind, FinancialTransaction]) -> Settlement:
        deposit = paid_minor(payments, TransactionKind.DEPOSIT_RECEIVED)
        penalty = rental.penalty.amount_minor if rental.penalty is not None else 0
        applied = min(deposit, penalty)
        days = rental.billable_days()
        return Settlement(days, rental.daily_rate_minor * days, penalty, applied, deposit - applied, penalty - applied)

    def settle(self, db: Session, rental: Rental, actor_id: int, now: datetime, confirmations: dict) -> None:
        if rental.returned_at is None or now < rental.returned_at:
            raise ApplicationError("financial_conflict", "Остаточний розрахунок можливий після повернення.")
        payments = payment_index(rental)
        if (set(payments) != {TransactionKind.DEPOSIT_RECEIVED} or
            paid_minor(payments, TransactionKind.DEPOSIT_RECEIVED) != rental.deposit_due_minor):
            raise ApplicationError("financial_conflict", "Перед розрахунком очікується один повний внесок застави.")
        if (rental.penalty is None) != (rental.return_condition == ReturnCondition.GOOD):
            raise ApplicationError("financial_conflict", "Нарахований штраф не узгоджується з оцінкою стану.")

        amounts = self.calculate(rental, payments)
        if amounts.rental_payment_minor > MAX_MONEY_MINOR:
            raise ApplicationError("amount_limit", "Остаточна плата перевищує технічну межу.")
        required = {"rentalPaymentReceived": amounts.rental_payment_minor, "depositRefunded": amounts.refund_minor,
                    "penaltyPaymentReceived": amounts.penalty_cash_minor}
        missing = {name: "Потрібне підтвердження." for name, amount in required.items()
                   if amount and not confirmations.get(name)}
        if missing:
            raise ApplicationError("payment_confirmation_required", "Підтвердьте всі ненульові операції.", missing)

        for kind, amount in ((TransactionKind.RENTAL_RECEIVED, amounts.rental_payment_minor),
                             (TransactionKind.DEPOSIT_REFUNDED, amounts.refund_minor),
                             (TransactionKind.DEPOSIT_APPLIED, amounts.applied_minor),
                             (TransactionKind.PENALTY_RECEIVED, amounts.penalty_cash_minor)):
            if amount:
                self.record(db, rental, actor_id, now, kind, amount)
        rental.settle()

    @staticmethod
    def record(db: Session, rental: Rental, actor_id: int, now: datetime, kind: TransactionKind, amount: int) -> None:
        db.add(FinancialTransaction(rental_id=rental.id, actor_user_id=actor_id, kind=kind,
                                    amount_minor=amount, posted_at=now))
