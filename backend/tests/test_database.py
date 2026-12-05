from datetime import UTC, date, datetime

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError, OperationalError

from backend.app import create_app
from backend.app.domain.models import (
    Car,
    Customer,
    FinancialTransaction,
    Penalty,
    Rental,
    RentalAction,
    RentalEvent,
    RentalStatus,
    ReturnCondition,
    TransactionKind,
    User,
    UserRole,
)
from backend.app.persistence.transactions import Database


RECORDED = datetime(2026, 5, 15, 9, tzinfo=UTC)
ISSUED = datetime(2026, 5, 16, 9, tzinfo=UTC)
RETURNED = datetime(2026, 5, 19, 9, tzinfo=UTC)


def make_car(code="TEST-01"):
    return Car(inventory_code=code, brand="Ford", model="Focus", car_type="HATCHBACK", model_year=2020,
               acquisition_cost_minor=45_000_000, base_daily_rate_minor=120_000, created_at=RECORDED)


def make_rental(customer_id, car_id, **changes):
    fields = dict(customer_id=customer_id, car_id=car_id, planned_start_date=date(2026, 5, 16),
                  expected_return_date=date(2026, 5, 19), created_at=RECORDED, model_year_snapshot=2020,
                  acquisition_cost_minor_snapshot=45_000_000, base_daily_rate_minor_snapshot=120_000,
                  strategy_code="STANDARD", pricing_version="v1", daily_rate_minor=105_600,
                  deposit_due_minor=2_250_000)
    return Rental(**(fields | changes))


@pytest.fixture
def rental_records(database):
    with database.transaction() as session:
        user = User(email="client@example.test", password_hash="fixture", role=UserRole.CUSTOMER,
                    created_at=RECORDED)
        car = make_car()
        session.add_all([user, car])
        session.flush()
        customer = Customer(user_id=user.id, full_name="Тест Клієнт", address="Тестова адреса", phone="+380000000000")
        session.add(customer)
        session.flush()
        rental = make_rental(customer.id, car.id)
        session.add(rental)
        session.flush()
        return user.id, customer.id, car.id, rental.id


def test_factory_isolates_paths_without_creating_files(app, tmp_path, monkeypatch):
    env_path = tmp_path / "from-env.sqlite3"
    monkeypatch.setenv("CAR_RENTAL_DATABASE_PATH", str(env_path))
    another = create_app()
    assert another.extensions["database"].path == env_path
    assert app.extensions["database"].path == tmp_path / "local.sqlite3"
    assert another.extensions["database"].engine is not app.extensions["database"].engine
    assert another.test_client().get("/api/v1/health").get_json() == {"status": "ok"}
    assert list(tmp_path.iterdir()) == []


def test_schema_contains_expected_columns_foreign_keys_and_indexes(database):
    columns = {
        "users": "id email password_hash role is_active created_at",
        "customers": "id user_id full_name address phone",
        "cars": "id inventory_code brand model car_type model_year acquisition_cost_minor base_daily_rate_minor "
                "operational_status created_at archived_at",
        "rentals": "id customer_id car_id status planned_start_date expected_return_date created_at issued_at "
                   "returned_at issue_condition_note return_condition return_condition_note model_year_snapshot "
                   "acquisition_cost_minor_snapshot base_daily_rate_minor_snapshot strategy_code pricing_version "
                   "daily_rate_minor deposit_due_minor",
        "rental_events": "id rental_id actor_user_id action from_status to_status recorded_at note idempotency_key request_hash",
        "penalties": "id rental_id amount_minor policy_version",
        "financial_transactions": "id rental_id kind amount_minor posted_at actor_user_id",
    }
    foreign_keys = {
        "customers": {"user_id": "users"},
        "rentals": {"customer_id": "customers", "car_id": "cars"},
        "rental_events": {"rental_id": "rentals", "actor_user_id": "users"},
        "penalties": {"rental_id": "rentals"},
        "financial_transactions": {"rental_id": "rentals", "actor_user_id": "users"},
    }
    assert database.path.is_file()
    with database.engine.connect() as connection:
        schema = inspect(connection)
        assert set(schema.get_table_names()) == columns.keys()
        for table, fields in columns.items():
            assert {column["name"] for column in schema.get_columns(table)} == set(fields.split())
            assert schema.get_pk_constraint(table)["constrained_columns"] == ["id"]
            actual = schema.get_foreign_keys(table)
            assert {fk["constrained_columns"][0]: fk["referred_table"] for fk in actual} == foreign_keys.get(table, {})
            assert all(fk["options"]["ondelete"] == "RESTRICT" and fk["referred_columns"] == ["id"] for fk in actual)
        indexes = {index["name"]: index for index in schema.get_indexes("rentals")}
        assert indexes["ix_rentals_customer_created"]["column_names"] == ["customer_id", "created_at"]
        assert indexes["ix_rentals_car_status_period"]["column_names"] == ["car_id", "status", "planned_start_date", "expected_return_date"]
        active = indexes["uq_rentals_active_car"]
        assert active["unique"] and active["column_names"] == ["car_id"]
        assert str(active["dialect_options"]["sqlite_where"]) == "status = 'ACTIVE'"
        assert {i["name"] for i in schema.get_indexes("rental_events")} == {"ix_rental_events_rental_id"}
        assert {i["name"] for i in schema.get_indexes("financial_transactions")} == {"ix_financial_transactions_posted_rental"}
        assert connection.exec_driver_sql("PRAGMA integrity_check").scalar_one() == "ok"
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_mapped_relationships_round_trip_after_reopening(database, rental_records):
    actor_id, customer_id, car_id, rental_id = rental_records
    with database.transaction() as session:
        session.get(Car, car_id).base_daily_rate_minor = 130_000
        rental = session.get(Rental, rental_id)
        rental.status = RentalStatus.RETURNED
        rental.issued_at = ISSUED
        rental.returned_at = RETURNED
        rental.return_condition = ReturnCondition.MINOR_DAMAGE
        rental.return_condition_note = "Тестове пошкодження"
        session.add(make_rental(customer_id, car_id, status=RentalStatus.CANCELLED))
        session.add(RentalEvent(rental_id=rental_id, actor_user_id=actor_id, action=RentalAction.REQUEST,
                                to_status=RentalStatus.REQUESTED, recorded_at=RECORDED, idempotency_key="request-1",
                                request_hash="payload"))
        session.add(Penalty(rental_id=rental_id, amount_minor=1_000, policy_version="v1"))
        session.add(FinancialTransaction(rental_id=rental_id, actor_user_id=actor_id, kind=TransactionKind.DEPOSIT_RECEIVED,
                                          amount_minor=2_250_000, posted_at=ISSUED))

    with Database(database.path).transaction() as session:
        rental = session.get(Rental, rental_id)
        assert rental.customer.user.customer is rental.customer
        assert rental.customer.user.role is UserRole.CUSTOMER
        assert len(rental.customer.rentals) == len(rental.car.rentals) == 2
        assert rental.car.base_daily_rate_minor == 130_000
        assert rental.base_daily_rate_minor_snapshot == 120_000
        assert rental.expected_return_date == date(2026, 5, 19)
        assert rental.created_at == RECORDED
        assert rental.events[0].actor.rental_events == rental.events
        assert rental.penalty.amount_minor == 1_000
        assert rental.financial_transactions[0].actor.financial_transactions == rental.financial_transactions


def test_foreign_keys_enabled_on_every_connection_and_invalid_reference_rejected(database):
    for _ in range(2):
        with database.engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
            assert connection.exec_driver_sql("PRAGMA busy_timeout").scalar_one() == 5000
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        with database.transaction() as session:
            session.add(Customer(user_id=9001, full_name="Test", address="Test", phone="+380000000000"))


@pytest.mark.parametrize(("statement", "args", "reason"), [
    ("UPDATE users SET role = ?", ("SUPERUSER",), "role"),
    ("UPDATE users SET email = ?", ("UPPER@example.test",), "normalized_email"),
    ("UPDATE cars SET operational_status = ?", ("RETIRED",), "operational_status"),
    ("UPDATE cars SET operational_status = ?", ("ARCHIVED",), "archive_state"),
    ("UPDATE cars SET archived_at = ?", ("2026-05-16T09:00:00Z",), "archive_state"),
    ("UPDATE cars SET created_at = ?", ("2026-05-15T09:00:00+00:00",), "created_at_utc"),
    ("UPDATE cars SET acquisition_cost_minor = ?", (-1,), "acquisition_cost_minor_range"),
    ("UPDATE cars SET acquisition_cost_minor = ?", (100.5,), "acquisition_cost_minor_range"),
    ("UPDATE cars SET base_daily_rate_minor = ?", (10_000_001,), "base_daily_rate_minor_range"),
    ("UPDATE rentals SET deposit_due_minor = ?", (10_000_000_001,), "deposit_due_minor_range"),
    ("UPDATE rentals SET planned_start_date = ?", ("2026-02-30",), "planned_start_date_date"),
    ("UPDATE rentals SET expected_return_date = ?", ("2026-05-16",), "planned_period"),
    ("UPDATE rentals SET expected_return_date = ?", ("2026-12-19",), "planned_period"),
    ("UPDATE rentals SET status = ?", ("EXPIRED",), "status"),
    ("UPDATE rentals SET status = ?", ("ACTIVE",), "issue_state"),
    ("UPDATE rentals SET status = ?, issued_at = ?, returned_at = ?, return_condition = ?",
     ("RETURNED", "2026-05-19T09:00:00Z", "2026-05-16T09:00:00Z", "GOOD"), "return_state"),
])
def test_sqlite_checks_reject_invalid_data(database, rental_records, statement, args, reason):
    with pytest.raises(IntegrityError, match=reason):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(statement, args)


@pytest.mark.parametrize(("operation", "table"), [
    ("INSERT INTO users (email,password_hash,role,is_active,created_at) "
     "SELECT email,password_hash,role,is_active,created_at FROM users", "users.email"),
    ("INSERT INTO customers (user_id,full_name,address,phone) SELECT user_id,full_name,address,phone FROM customers",
     "customers.user_id"),
    ("INSERT INTO cars (inventory_code,brand,model,car_type,model_year,acquisition_cost_minor,base_daily_rate_minor,"
     "operational_status,created_at) SELECT inventory_code,brand,model,car_type,model_year,acquisition_cost_minor,"
     "base_daily_rate_minor,operational_status,created_at FROM cars", "cars.inventory_code"),
])
def test_unique_identity_fields(database, rental_records, operation, table):
    with pytest.raises(IntegrityError, match=table):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(operation)


def test_active_only_unique_per_car(database, rental_records):
    _, customer_id, car_id, _ = rental_records
    with database.transaction() as session:
        session.add(make_rental(customer_id, car_id, status=RentalStatus.RETURNED, issued_at=ISSUED,
                                returned_at=RETURNED, return_condition=ReturnCondition.GOOD))
        session.add(make_rental(customer_id, car_id, status=RentalStatus.ACTIVE, issued_at=ISSUED))
    with pytest.raises(IntegrityError, match="rentals.car_id"):
        with database.transaction() as session:
            session.add(make_rental(customer_id, car_id, status=RentalStatus.ACTIVE, issued_at=ISSUED))
    with database.transaction() as session:
        assert len(session.scalars(select(Rental).where(Rental.car_id == car_id)).all()) == 3


@pytest.mark.parametrize("record_type", [Penalty, RentalEvent, FinancialTransaction])
def test_duplicate_penalty_command_or_transaction_is_rejected(database, rental_records, record_type):
    actor_id, _, _, rental_id = rental_records
    fields = {
        Penalty: dict(rental_id=rental_id, amount_minor=1, policy_version="v1"),
        RentalEvent: dict(rental_id=rental_id, actor_user_id=actor_id, action=RentalAction.REQUEST,
                          to_status=RentalStatus.REQUESTED, recorded_at=RECORDED, idempotency_key="key", request_hash="hash"),
        FinancialTransaction: dict(rental_id=rental_id, actor_user_id=actor_id, kind=TransactionKind.DEPOSIT_RECEIVED,
                                   amount_minor=100, posted_at=RECORDED),
    }
    with database.transaction() as session:
        session.add(record_type(**fields[record_type]))
    with pytest.raises(IntegrityError, match="UNIQUE constraint failed"):
        with database.transaction() as session:
            session.add(record_type(**fields[record_type]))


def test_delete_restrict_preserves_history_even_when_relationship_is_loaded(database, rental_records):
    actor_id, _, _, rental_id = rental_records
    with database.transaction() as session:
        session.add(RentalEvent(rental_id=rental_id, actor_user_id=actor_id, action=RentalAction.REQUEST,
                                to_status=RentalStatus.REQUESTED, recorded_at=RECORDED, idempotency_key="key",
                                request_hash="hash"))
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        with database.transaction() as session:
            rental = session.get(Rental, rental_id)
            assert len(rental.events) == 1
            session.delete(rental)
    with database.transaction() as session:
        assert len(session.get(Rental, rental_id).events) == 1


def test_immediate_transaction_locks_before_read_and_rolls_back_related_writes(database):
    with pytest.raises(RuntimeError, match="simulated failure"):
        with database.transaction(immediate=True) as session:
            connection = session.connection()
            assert connection.connection.driver_connection.in_transaction
            with database.engine.connect() as competitor:
                competitor.execution_options(sqlite_begin_immediate=True)
                competitor.connection.driver_connection.execute("PRAGMA busy_timeout = 0")
                with pytest.raises(OperationalError, match="database is locked"):
                    competitor.begin()
            user = User(email="rollback@example.test", password_hash="fixture", role=UserRole.CUSTOMER,
                        created_at=RECORDED)
            session.add(user)
            session.flush()
            session.add(Customer(user_id=user.id, full_name="Test", address="Test", phone="+380000000000"))
            session.flush()
            assert session.scalar(select(Customer).where(Customer.user_id == user.id)) is not None
            raise RuntimeError("simulated failure")

    with database.transaction(immediate=True) as session:
        assert session.scalar(select(User)) is None
        assert session.scalar(select(Customer)) is None
