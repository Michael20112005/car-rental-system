from datetime import UTC, date, datetime, timedelta

import pytest

from backend.app.domain.models import Car, Rental, RentalStatus, ReturnCondition
from backend.app.domain.pricing import LongTermPricing, PricingService, StandardPricing
from backend.app.domain.rental_states import ClosedState, ConfirmedState, InvalidTransition
from test_database import rental_records


START = date(2026, 12, 10)
ISSUED = datetime(2026, 12, 10, 8, tzinfo=UTC)


def reference_car(**changes):
    fields = dict(inventory_code="DOMAIN-1", brand="Toyota", model="Corolla", car_type="SEDAN", model_year=2022,
                  acquisition_cost_minor=40_000_000, base_daily_rate_minor=100_000, created_at=ISSUED)
    return Car(**(fields | changes))


def reference_rental():
    return Rental(customer_id=1, car_id=1, planned_start_date=START, expected_return_date=START + timedelta(days=7),
                  created_at=ISSUED, model_year_snapshot=2022, acquisition_cost_minor_snapshot=40_000_000,
                  base_daily_rate_minor_snapshot=100_000, strategy_code="LONG_TERM", pricing_version="v1",
                  daily_rate_minor=82_800, deposit_due_minor=2_000_000)


@pytest.mark.parametrize(("days", "strategy", "daily", "rental"), (
    (6, "STANDARD", 92_000, 552_000), (7, "LONG_TERM", 82_800, 579_600),
))
def test_reference_quotes_a_and_b(days, strategy, daily, rental):
    quote = PricingService().quote(reference_car(), START, START + timedelta(days=days))
    assert (quote.strategy_code, quote.days, quote.daily_rate_minor, quote.planned_rental_minor,
            quote.deposit_due_minor) == (strategy, days, daily, rental, 2_000_000)


def test_both_strategies_take_same_arguments_and_round_once():
    car = reference_car(base_daily_rate_minor=102, acquisition_cost_minor=110)
    standard = StandardPricing().quote(car, START, 7)
    long_term = LongTermPricing().quote(car, START, 7)
    assert (standard.daily_rate_minor, long_term.daily_rate_minor) == (94, 84)
    assert standard.deposit_due_minor == long_term.deposit_due_minor == 6
    assert StandardPricing().quote(reference_car(model_year=1990), START, 1).daily_rate_minor == 80_000
    assert StandardPricing().quote(reference_car(model_year=2027), START, 1).daily_rate_minor == 100_000


def test_state_delegates_dates_notes_and_approved_transitions():
    rental = reference_rental()
    with pytest.raises(InvalidTransition):
        rental.record_return(ISSUED, ReturnCondition.GOOD, None)
    rental.confirm()
    rental.issue(ISSUED, "Огляд перед видачею")
    assert rental.status is RentalStatus.ACTIVE and rental.issued_at == ISSUED
    with pytest.raises(InvalidTransition):
        rental.cancel()
    with pytest.raises(InvalidTransition):
        rental.record_return(ISSUED - timedelta(seconds=1), ReturnCondition.GOOD, None)
    with pytest.raises(InvalidTransition):
        rental.record_return(ISSUED, ReturnCondition.MAJOR_DAMAGE, None)
    rental.record_return(ISSUED + timedelta(days=9), ReturnCondition.MINOR_DAMAGE, "Подряпина")
    assert rental.status is RentalStatus.RETURNED and rental.return_condition_note == "Подряпина"
    assert rental.billable_days() == 9 and rental.overdue_days(START) == 2
    rental.settle()
    assert rental.status is RentalStatus.COMPLETED and isinstance(rental.state, ClosedState)
    with pytest.raises(InvalidTransition):
        rental.settle()


def test_billable_days_and_overdue_cutoff_follow_kyiv_midnight():
    rental = reference_rental()
    rental.confirm()
    rental.issue(ISSUED, "Огляд")
    rental.record_return(datetime(2026, 12, 17, 22, tzinfo=UTC), ReturnCondition.GOOD, None)
    assert rental.billable_days() == 8 and rental.overdue_days(START) == 1


@pytest.mark.parametrize("confirmed", [False, True])
def test_cancel_is_terminal_before_issue(confirmed):
    rental = reference_rental()
    if confirmed:
        rental.confirm()
    rental.cancel()
    assert rental.status is RentalStatus.CANCELLED and isinstance(rental.state, ClosedState)
    with pytest.raises(InvalidTransition):
        rental.issue(ISSUED, "Огляд")


def test_reloaded_rental_reconstructs_state(database, rental_records):
    rental_id = rental_records[-1]
    with database.transaction() as db:
        db.get(Rental, rental_id).confirm()
    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        assert isinstance(rental.state, ConfirmedState)
        rental.cancel()
    with database.transaction() as db:
        assert isinstance(db.get(Rental, rental_id).state, ClosedState)
