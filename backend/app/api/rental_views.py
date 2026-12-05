from datetime import datetime

from ..application.rental_facade import Receipt
from ..application.settlement import SettlementService, paid_minor, payment_index
from ..domain.models import Rental, RentalStatus, TransactionKind
from ..domain.pricing import Quote


def utc_text(moment: datetime | None) -> str | None:
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z") if moment else None


def quote_json(available: bool, quote: Quote) -> dict:
    return {"available": available, "days": quote.days, "strategy": quote.strategy_code,
            "dailyRateMinor": quote.daily_rate_minor, "plannedRentalMinor": quote.planned_rental_minor,
            "depositDueMinor": quote.deposit_due_minor, "currency": "UAH"}


def receipt_json(receipt: Receipt) -> dict:
    return {"rentalId": receipt.rental_id, "eventId": receipt.event_id, "status": receipt.status,
            "recordedAt": utc_text(receipt.recorded_at)}


def summary_json(rental: Rental, *, admin: bool) -> dict:
    car = rental.car
    result = {"id": rental.id, "status": rental.status,
              "car": {"id": car.id, "brand": car.brand, "model": car.model, "modelYear": rental.model_year_snapshot},
              "plannedStartDate": rental.planned_start_date.isoformat(),
              "expectedReturnDate": rental.expected_return_date.isoformat(),
              "createdAt": utc_text(rental.created_at), "issuedAt": utc_text(rental.issued_at),
              "returnedAt": utc_text(rental.returned_at), "plannedDays": rental.planned_days,
              "dailyRateMinor": rental.daily_rate_minor, "plannedRentalMinor": rental.planned_rental_minor,
              "depositDueMinor": rental.deposit_due_minor, "strategy": rental.strategy_code,
              "pricingVersion": rental.pricing_version, "currency": "UAH"}
    if admin:
        result["customerId"] = rental.customer_id
    return result


def deposit_json(rental: Rental) -> dict:
    payments = payment_index(rental)
    received = paid_minor(payments, TransactionKind.DEPOSIT_RECEIVED)
    refunded = paid_minor(payments, TransactionKind.DEPOSIT_REFUNDED)
    applied = paid_minor(payments, TransactionKind.DEPOSIT_APPLIED)
    result = {"expectedMinor": rental.deposit_due_minor, "receivedMinor": received, "refundedMinor": refunded,
              "appliedMinor": applied, "balanceMinor": received - refunded - applied, "currency": "UAH"}
    for field, kind in (("receivedAt", TransactionKind.DEPOSIT_RECEIVED),
                        ("refundedAt", TransactionKind.DEPOSIT_REFUNDED),
                        ("appliedAt", TransactionKind.DEPOSIT_APPLIED)):
        payment = payments.get(kind)
        result[field] = utc_text(payment.posted_at) if payment else None
    return result


def penalty_json(rental: Rental) -> dict:
    if rental.penalty is None:
        return {"penalty": None}
    payments = payment_index(rental)
    paid = paid_minor(payments, TransactionKind.DEPOSIT_APPLIED) + paid_minor(payments, TransactionKind.PENALTY_RECEIVED)
    return {"penalty": {"amountMinor": rental.penalty.amount_minor, "condition": rental.return_condition,
                        "description": rental.return_condition_note, "paidMinor": paid,
                        "balanceMinor": rental.penalty.amount_minor - paid, "currency": "UAH"}}


def settlement_json(rental: Rental, settlement: SettlementService) -> dict | None:
    if rental.status not in (RentalStatus.RETURNED, RentalStatus.COMPLETED):
        return None
    payments = payment_index(rental)
    amounts = settlement.calculate(rental, payments)
    return {"billableDays": amounts.billable_days, "rentalPaymentMinor": amounts.rental_payment_minor,
            "rentalReceivedMinor": paid_minor(payments, TransactionKind.RENTAL_RECEIVED), "penaltyMinor": amounts.penalty_minor,
            "depositAppliedMinor": amounts.applied_minor, "depositRefundMinor": amounts.refund_minor,
            "penaltyCashMinor": amounts.penalty_cash_minor}
