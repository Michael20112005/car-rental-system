from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError

from backend.app.application.errors import ApplicationError
from backend.app.application.rental_facade import CommandIdentity, RentalFacade
from backend.app.application.settlement import payment_index
from backend.app.domain.models import Car, CarStatus, Customer, Rental, RentalAction, RentalStatus, ReturnCondition, User, UserRole
from backend.app.domain.money import MAX_DAILY_RATE_MINOR
from test_rental_domain import ISSUED, START, reference_car


@dataclass
class Clock:
    now: datetime = ISSUED

    def __call__(self):
        return self.now


def identity():
    key = str(uuid4())
    return CommandIdentity(key, sha256(key.encode()).hexdigest())


def agreed_rental(car_id, days=7, start=START):
    return {"carId": car_id, "startDate": start, "endDate": start + timedelta(days=days),
            "expectedRentalMinor": (92_000 if days < 7 else 82_800) * days, "expectedDepositMinor": 2_000_000}


@pytest.fixture
def workflow(database):
    with database.transaction() as db:
        client = User(email="rental@example.test", password_hash="fixture", role=UserRole.CUSTOMER, created_at=ISSUED)
        admin = User(email="operator@example.test", password_hash="fixture", role=UserRole.ADMIN, created_at=ISSUED)
        car = reference_car()
        db.add_all([client, admin, car])
        db.flush()
        db.add(Customer(user_id=client.id, full_name="Тест Клієнт", address="Тестова адреса", phone="+380000000000"))
        ids = client.id, admin.id, car.id
    clock = Clock()
    return RentalFacade(database, clock), clock, *ids


def confirmed_rental(workflow):
    facade, _, client, admin, car = workflow
    receipt = facade.request(client, identity(), agreed_rental(car))
    facade.confirm(admin, identity(), receipt.rental_id)
    return receipt.rental_id


ISSUE = {"conditionNote": "Виконано огляд", "depositReceived": True}
PAYMENTS = {"rentalPaymentReceived": True, "depositRefunded": True, "penaltyPaymentReceived": True}


@pytest.mark.parametrize(("case", "days", "condition", "penalty", "refund", "direct", "rent", "income"), [
    ("C", 7, ReturnCondition.GOOD, 0, 2_000_000, 0, 579_600, 579_600),
    ("D", 9, ReturnCondition.MINOR_DAMAGE, 200_000, 1_800_000, 0, 745_200, 945_200),
    ("E", 7, ReturnCondition.MAJOR_DAMAGE, 2_400_000, 0, 400_000, 579_600, 2_979_600),
    ("early", 1, ReturnCondition.GOOD, 0, 2_000_000, 0, 579_600, 579_600),
])
def test_reference_settlements_record_exact_amounts(database, workflow, case, days, condition, penalty, refund, direct,
                                                  rent, income):
    facade, clock, _, admin, _ = workflow
    rental_id = confirmed_rental(workflow)
    facade.issue(admin, identity(), rental_id, ISSUE)
    clock.now += timedelta(days=days)
    facade.record_return(admin, identity(), rental_id, {"condition": condition, "conditionNote": "Опис огляду"})
    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        assert rental.status is RentalStatus.RETURNED
        assert {kind.value for kind in payment_index(rental)} == {"DEPOSIT_RECEIVED"}
        assert (rental.penalty.amount_minor if rental.penalty else 0) == penalty, case
        assert rental.car.operational_status is (CarStatus.READY if penalty == 0 else CarStatus.MAINTENANCE)

    with pytest.raises(ApplicationError, match="ненульові") as error:
        facade.settle(admin, identity(), rental_id, {})
    assert set(error.value.fields) == {field for field, required in (
        ("rentalPaymentReceived", rent), ("depositRefunded", refund), ("penaltyPaymentReceived", direct)
    ) if required}

    settle_key = identity()
    receipt = facade.settle(admin, settle_key, rental_id, PAYMENTS)
    assert receipt.status is RentalStatus.COMPLETED
    assert facade.settle(admin, settle_key, rental_id, PAYMENTS) == receipt
    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        ledger = {kind.value: row.amount_minor for kind, row in payment_index(rental).items()}
        applied = 2_000_000 - refund
        assert ledger == {key: value for key, value in {
            "DEPOSIT_RECEIVED": 2_000_000, "RENTAL_RECEIVED": rent, "DEPOSIT_REFUNDED": refund,
            "DEPOSIT_APPLIED": applied, "PENALTY_RECEIVED": direct,
        }.items() if value}, case
        assert ledger["DEPOSIT_RECEIVED"] - refund - applied == 0
        assert applied + direct == penalty and rent + applied + direct == income
        assert [event.action for event in rental.events] == [RentalAction.REQUEST, RentalAction.CONFIRM,
                                                            RentalAction.ISSUE, RentalAction.RETURN, RentalAction.SETTLE]


@pytest.mark.parametrize("action", ["ISSUE", "RETURN", "SETTLE"])
def test_event_failure_rolls_back_flushed_state_and_financial_records(database, workflow, action):
    facade, clock, _, admin, _ = workflow
    rental_id = confirmed_rental(workflow)
    if action != "ISSUE":
        facade.issue(admin, identity(), rental_id, ISSUE)
        clock.now += timedelta(days=7)
    damage = {"condition": ReturnCondition.MINOR_DAMAGE, "conditionNote": "Подряпина після прокату"}
    if action == "SETTLE":
        facade.record_return(admin, identity(), rental_id, damage)
    with database.engine.begin() as connection:
        connection.exec_driver_sql(f"""
            CREATE TRIGGER test_abort_event BEFORE INSERT ON rental_events
            WHEN new.action = '{action}' BEGIN SELECT RAISE(ABORT, 'simulated failure'); END
        """)

    with pytest.raises(IntegrityError, match="simulated failure"):
        if action == "ISSUE":
            facade.issue(admin, identity(), rental_id, ISSUE)
        elif action == "RETURN":
            facade.record_return(admin, identity(), rental_id, damage)
        else:
            facade.settle(admin, identity(), rental_id, PAYMENTS)

    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        assert action not in {event.action for event in rental.events}
        if action == "ISSUE":
            assert rental.status is RentalStatus.CONFIRMED and rental.issued_at is None
            assert rental.financial_transactions == []
        elif action == "RETURN":
            assert rental.status is RentalStatus.ACTIVE and rental.returned_at is None
            assert rental.penalty is None and rental.car.operational_status is CarStatus.READY
            assert len(rental.financial_transactions) == 1
        else:
            assert rental.status is RentalStatus.RETURNED and rental.penalty.amount_minor == 200_000
            assert len(rental.financial_transactions) == 1


def test_simultaneous_confirmations_have_one_winner(database, workflow):
    facade, clock, client, admin, car = workflow
    ids = [facade.request(client, identity(), agreed_rental(car)).rental_id for _ in range(2)]
    barrier = Barrier(2, timeout=5)
    connections = []

    def rendezvous(connection, _record):
        connections.append(connection)
        barrier.wait()

    def attempt(rental_id):
        separate_facade = RentalFacade(database, clock)
        try:
            return separate_facade.confirm(admin, identity(), rental_id).status.value
        except ApplicationError as error:
            return error.code

    event.listen(database.engine, "connect", rendezvous)
    try:
        with ThreadPoolExecutor(2) as executor:
            results = list(executor.map(attempt, ids))
    finally:
        event.remove(database.engine, "connect", rendezvous)
    assert len(connections) == 2 and connections[0] is not connections[1]
    assert sorted(results) == ["CONFIRMED", "period_conflict"]
    with database.transaction() as db:
        assert {rental.status for rental in db.scalars(select(Rental))} == {RentalStatus.CONFIRMED, RentalStatus.REQUESTED}


def test_adjacent_reservation_cannot_issue_until_physical_return(database, workflow):
    facade, clock, client, admin, car = workflow
    first = facade.request(client, identity(), agreed_rental(car, days=1)).rental_id
    second = facade.request(client, identity(), agreed_rental(car, days=1, start=START + timedelta(days=1))).rental_id
    facade.confirm(admin, identity(), first)
    facade.confirm(admin, identity(), second)
    facade.issue(admin, identity(), first, ISSUE)
    clock.now += timedelta(days=1)
    with pytest.raises(ApplicationError, match="ще не повернув"):
        facade.issue(admin, identity(), second, ISSUE)
    facade.record_return(admin, identity(), first, {"condition": ReturnCondition.GOOD})
    assert facade.issue(admin, identity(), second, ISSUE).status is RentalStatus.ACTIVE
    with database.transaction() as db:
        assert db.get(Rental, first).status is RentalStatus.RETURNED
        assert len(db.scalars(select(Rental).where(Rental.status == RentalStatus.ACTIVE)).all()) == 1


def test_concurrent_issue_with_different_keys_creates_one_deposit(database, workflow):
    facade, clock, _, admin, _ = workflow
    rental_id = confirmed_rental(workflow)
    barrier = Barrier(2, timeout=5)

    def attempt(key):
        barrier.wait()
        try:
            return RentalFacade(database, clock).issue(admin, key, rental_id, ISSUE).status.value
        except ApplicationError as error:
            return error.code

    with ThreadPoolExecutor(2) as executor:
        results = list(executor.map(attempt, (identity(), identity())))
    assert sorted(results) == ["ACTIVE", "invalid_transition"]
    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        assert len(rental.financial_transactions) == 1
        assert sum(event.action == RentalAction.ISSUE for event in rental.events) == 1


def test_admin_can_close_an_active_rental_after_customer_deactivation(database, workflow):
    facade, _, client, admin, _ = workflow
    rental_id = confirmed_rental(workflow)
    facade.issue(admin, identity(), rental_id, ISSUE)
    with database.transaction() as db:
        db.get(User, client).is_active = False
    facade.record_return(admin, identity(), rental_id, {"condition": ReturnCondition.GOOD})
    assert facade.settle(admin, identity(), rental_id, PAYMENTS).status is RentalStatus.COMPLETED


def test_excessive_final_amount_blocks_settlement_without_undoing_return(database, workflow):
    facade, clock, client, admin, car_id = workflow
    with database.transaction() as db:
        car = db.get(Car, car_id)
        car.model_year = START.year
        car.base_daily_rate_minor = MAX_DAILY_RATE_MINOR
    values = agreed_rental(car_id, days=1) | {"expectedRentalMinor": MAX_DAILY_RATE_MINOR}
    rental_id = facade.request(client, identity(), values).rental_id
    facade.confirm(admin, identity(), rental_id)
    facade.issue(admin, identity(), rental_id, ISSUE)
    clock.now += timedelta(days=1001)
    facade.record_return(admin, identity(), rental_id, {"condition": ReturnCondition.GOOD})
    with pytest.raises(ApplicationError) as refused:
        facade.settle(admin, identity(), rental_id, PAYMENTS)
    assert refused.value.code == "amount_limit"
    with database.transaction() as db:
        rental = db.get(Rental, rental_id)
        assert rental.status is RentalStatus.RETURNED and len(rental.financial_transactions) == 1
