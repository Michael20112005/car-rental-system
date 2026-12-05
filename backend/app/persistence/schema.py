from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
)

from ..domain.models import CarStatus, RentalAction, RentalStatus, ReturnCondition, TransactionKind, UserRole
from .types import CalendarDate, MinorUnits, UtcSeconds


MAX_MONEY_MINOR = 10_000_000_000
MAX_DAILY_RATE_MINOR = 10_000_000

metadata = MetaData(naming_convention={
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
})


def required_fk(name, target):
    return Column(name, Integer, ForeignKey(target, ondelete="RESTRICT"), nullable=False)


def enum_type(values, name):
    return Enum(values, name=name, native_enum=False, create_constraint=True, validate_strings=True)


def nonblank(name):
    return CheckConstraint(f"typeof({name}) = 'text' AND length(trim({name})) > 0", name=f"{name}_nonblank")


def money_bounds(name, minimum=1, maximum=MAX_MONEY_MINOR):
    return CheckConstraint(f"typeof({name}) = 'integer' AND {name} BETWEEN {minimum} AND {maximum}",
                           name=f"{name}_range")


def model_year_bounds(name):
    return CheckConstraint(f"typeof({name}) = 'integer' AND {name} BETWEEN 1900 AND 9999", name=f"{name}_range")


def utc_format(name):
    return CheckConstraint(
        f"{name} IS NULL OR (substr({name}, 1, 4) >= '0001' "
        f"AND strftime('%Y-%m-%dT%H:%M:%SZ', {name}, '+0 seconds') IS {name})",
        name=f"{name}_utc",
    )


def date_format(name):
    return CheckConstraint(f"substr({name}, 1, 4) >= '0001' AND date({name}, '+0 days') IS {name}",
                           name=f"{name}_date")


users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("email", Text, unique=True, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", enum_type(UserRole, "role"), nullable=False),
    Column("is_active", Boolean(create_constraint=True, name="is_active"), nullable=False),
    Column("created_at", UtcSeconds(), nullable=False),
    CheckConstraint("typeof(email) = 'text' AND email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254",
                    name="normalized_email"),
    nonblank("password_hash"),
    utc_format("created_at"),
)

customers = Table(
    "customers", metadata,
    Column("id", Integer, primary_key=True),
    required_fk("user_id", "users.id"),
    Column("full_name", Text, nullable=False),
    Column("address", Text, nullable=False),
    Column("phone", Text, nullable=False),
    UniqueConstraint("user_id"),
    nonblank("full_name"),
    nonblank("address"),
    nonblank("phone"),
)

cars = Table(
    "cars", metadata,
    Column("id", Integer, primary_key=True),
    Column("inventory_code", Text, unique=True, nullable=False),
    Column("brand", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("car_type", Text, nullable=False),
    Column("model_year", Integer, nullable=False),
    Column("acquisition_cost_minor", MinorUnits(), nullable=False),
    Column("base_daily_rate_minor", MinorUnits(), nullable=False),
    Column("operational_status", enum_type(CarStatus, "operational_status"), nullable=False),
    Column("created_at", UtcSeconds(), nullable=False),
    Column("archived_at", UtcSeconds()),
    nonblank("inventory_code"),
    nonblank("brand"),
    nonblank("model"),
    nonblank("car_type"),
    model_year_bounds("model_year"),
    money_bounds("acquisition_cost_minor", minimum=100),
    money_bounds("base_daily_rate_minor", minimum=100, maximum=MAX_DAILY_RATE_MINOR),
    utc_format("created_at"),
    utc_format("archived_at"),
    CheckConstraint("(operational_status = 'ARCHIVED') = (archived_at IS NOT NULL) "
                    "AND (archived_at IS NULL OR created_at <= archived_at)", name="archive_state"),
)

rentals = Table(
    "rentals", metadata,
    Column("id", Integer, primary_key=True),
    required_fk("customer_id", "customers.id"),
    required_fk("car_id", "cars.id"),
    Column("status", enum_type(RentalStatus, "status"), nullable=False),
    Column("planned_start_date", CalendarDate(), nullable=False),
    Column("expected_return_date", CalendarDate(), nullable=False),
    Column("created_at", UtcSeconds(), nullable=False),
    Column("issued_at", UtcSeconds()),
    Column("returned_at", UtcSeconds()),
    Column("issue_condition_note", Text),
    Column("return_condition", enum_type(ReturnCondition, "return_condition")),
    Column("return_condition_note", Text),
    Column("model_year_snapshot", Integer, nullable=False),
    Column("acquisition_cost_minor_snapshot", MinorUnits(), nullable=False),
    Column("base_daily_rate_minor_snapshot", MinorUnits(), nullable=False),
    Column("strategy_code", Text, nullable=False),
    Column("pricing_version", Text, nullable=False),
    Column("daily_rate_minor", MinorUnits(), nullable=False),
    Column("deposit_due_minor", MinorUnits(), nullable=False),
    date_format("planned_start_date"),
    date_format("expected_return_date"),
    utc_format("created_at"),
    utc_format("issued_at"),
    utc_format("returned_at"),
    model_year_bounds("model_year_snapshot"),
    money_bounds("acquisition_cost_minor_snapshot", minimum=100),
    money_bounds("base_daily_rate_minor_snapshot", minimum=100, maximum=MAX_DAILY_RATE_MINOR),
    money_bounds("daily_rate_minor", maximum=MAX_DAILY_RATE_MINOR),
    money_bounds("deposit_due_minor"),
    nonblank("strategy_code"),
    nonblank("pricing_version"),
    CheckConstraint("julianday(expected_return_date) - julianday(planned_start_date) BETWEEN 1 AND 90",
                    name="planned_period"),
    CheckConstraint("(status IN ('ACTIVE', 'RETURNED', 'COMPLETED')) = (issued_at IS NOT NULL) "
                    "AND (issued_at IS NOT NULL OR issue_condition_note IS NULL) "
                    "AND (issued_at IS NULL OR issued_at >= created_at)", name="issue_state"),
    CheckConstraint("(status IN ('RETURNED', 'COMPLETED')) = (returned_at IS NOT NULL) "
                    "AND (returned_at IS NULL OR returned_at >= issued_at) "
                    "AND (returned_at IS NOT NULL) = (return_condition IS NOT NULL) "
                    "AND (returned_at IS NOT NULL OR return_condition_note IS NULL) "
                    "AND (return_condition NOT IN ('MINOR_DAMAGE', 'MAJOR_DAMAGE') "
                    "OR coalesce(length(trim(return_condition_note)), 0) > 0)", name="return_state"),
)

Index("ix_rentals_customer_created", rentals.c.customer_id, rentals.c.created_at)
Index("ix_rentals_car_status_period", rentals.c.car_id, rentals.c.status,
      rentals.c.planned_start_date, rentals.c.expected_return_date)
Index("uq_rentals_active_car", rentals.c.car_id, unique=True, sqlite_where=rentals.c.status == RentalStatus.ACTIVE)

rental_events = Table(
    "rental_events", metadata,
    Column("id", Integer, primary_key=True),
    required_fk("rental_id", "rentals.id"),
    required_fk("actor_user_id", "users.id"),
    Column("action", enum_type(RentalAction, "action"), nullable=False),
    Column("from_status", enum_type(RentalStatus, "from_status")),
    Column("to_status", enum_type(RentalStatus, "to_status"), nullable=False),
    Column("recorded_at", UtcSeconds(), nullable=False),
    Column("note", Text),
    Column("idempotency_key", Text, nullable=False),
    Column("request_hash", Text, nullable=False),
    UniqueConstraint("actor_user_id", "idempotency_key"),
    nonblank("idempotency_key"),
    nonblank("request_hash"),
    utc_format("recorded_at"),
    CheckConstraint("(action = 'REQUEST') = (from_status IS NULL)", name="initial_state"),
    CheckConstraint("action <> 'CANCEL' OR coalesce(length(trim(note)), 0) > 0", name="cancel_reason"),
)

Index("ix_rental_events_rental_id", rental_events.c.rental_id, rental_events.c.id)

penalties = Table(
    "penalties", metadata,
    Column("id", Integer, primary_key=True),
    required_fk("rental_id", "rentals.id"),
    Column("amount_minor", MinorUnits(), nullable=False),
    Column("policy_version", Text, nullable=False),
    UniqueConstraint("rental_id"),
    money_bounds("amount_minor"),
    nonblank("policy_version"),
)

financial_transactions = Table(
    "financial_transactions", metadata,
    Column("id", Integer, primary_key=True),
    required_fk("rental_id", "rentals.id"),
    Column("kind", enum_type(TransactionKind, "kind"), nullable=False),
    Column("amount_minor", MinorUnits(), nullable=False),
    Column("posted_at", UtcSeconds(), nullable=False),
    required_fk("actor_user_id", "users.id"),
    UniqueConstraint("rental_id", "kind"),
    money_bounds("amount_minor"),
    utc_format("posted_at"),
)

Index("ix_financial_transactions_posted_rental", financial_transactions.c.posted_at,
      financial_transactions.c.rental_id)
