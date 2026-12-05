from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

if TYPE_CHECKING:
    from .rental_states import RentalState


def kyiv_date(moment: datetime) -> date:
    return moment.astimezone(ZoneInfo("Europe/Kyiv")).date()


class UserRole(StrEnum):
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"


class CarStatus(StrEnum):
    READY = "READY"
    MAINTENANCE = "MAINTENANCE"
    ARCHIVED = "ARCHIVED"


class RentalStatus(StrEnum):
    REQUESTED = "REQUESTED"
    CONFIRMED = "CONFIRMED"
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ReturnCondition(StrEnum):
    GOOD = "GOOD"
    MINOR_DAMAGE = "MINOR_DAMAGE"
    MAJOR_DAMAGE = "MAJOR_DAMAGE"


class RentalAction(StrEnum):
    REQUEST = "REQUEST"
    CONFIRM = "CONFIRM"
    CANCEL = "CANCEL"
    ISSUE = "ISSUE"
    RETURN = "RETURN"
    SETTLE = "SETTLE"


class TransactionKind(StrEnum):
    DEPOSIT_RECEIVED = "DEPOSIT_RECEIVED"
    DEPOSIT_REFUNDED = "DEPOSIT_REFUNDED"
    DEPOSIT_APPLIED = "DEPOSIT_APPLIED"
    RENTAL_RECEIVED = "RENTAL_RECEIVED"
    PENALTY_RECEIVED = "PENALTY_RECEIVED"


@dataclass(kw_only=True, eq=False)
class User:
    id: int | None = field(init=False, default=None)
    email: str
    password_hash: str = field(repr=False)
    role: UserRole
    created_at: datetime
    is_active: bool = True


@dataclass(kw_only=True, eq=False)
class Customer:
    id: int | None = field(init=False, default=None)
    user_id: int
    full_name: str
    address: str
    phone: str


@dataclass(kw_only=True, eq=False)
class Car:
    id: int | None = field(init=False, default=None)
    inventory_code: str
    brand: str
    model: str
    car_type: str
    model_year: int
    acquisition_cost_minor: int
    base_daily_rate_minor: int
    created_at: datetime
    operational_status: CarStatus = CarStatus.READY
    archived_at: datetime | None = None


@dataclass(kw_only=True, eq=False)
class Rental:
    id: int | None = field(init=False, default=None)
    customer_id: int
    car_id: int
    planned_start_date: date
    expected_return_date: date
    created_at: datetime
    model_year_snapshot: int
    acquisition_cost_minor_snapshot: int
    base_daily_rate_minor_snapshot: int
    strategy_code: str
    pricing_version: str
    daily_rate_minor: int
    deposit_due_minor: int
    status: RentalStatus = RentalStatus.REQUESTED
    issued_at: datetime | None = None
    returned_at: datetime | None = None
    issue_condition_note: str | None = None
    return_condition: ReturnCondition | None = None
    return_condition_note: str | None = None

    @property
    def state(self) -> RentalState:
        from .rental_states import STATES

        return STATES[self.status]

    @property
    def planned_days(self) -> int:
        return (self.expected_return_date - self.planned_start_date).days

    @property
    def planned_rental_minor(self) -> int:
        return self.daily_rate_minor * self.planned_days

    def billable_days(self) -> int:
        if self.issued_at is None or self.returned_at is None:
            return self.planned_days
        return max(self.planned_days, (kyiv_date(self.returned_at) - kyiv_date(self.issued_at)).days)

    def overdue_days(self, today: date) -> int:
        if self.issued_at is None:
            return 0
        end = kyiv_date(self.returned_at) if self.returned_at is not None else today
        return max(0, (end - self.expected_return_date).days)

    def confirm(self) -> None:
        self.state.confirm(self)

    def cancel(self) -> None:
        self.state.cancel(self)

    def issue(self, issued_at: datetime, condition_note: str) -> None:
        self.state.issue(self, issued_at, condition_note)

    def record_return(self, returned_at: datetime, condition: ReturnCondition, condition_note: str | None) -> None:
        self.state.record_return(self, returned_at, condition, condition_note)

    def settle(self) -> None:
        self.state.settle(self)


@dataclass(kw_only=True, eq=False)
class RentalEvent:
    id: int | None = field(init=False, default=None)
    rental_id: int
    actor_user_id: int
    action: RentalAction
    to_status: RentalStatus
    recorded_at: datetime
    idempotency_key: str
    request_hash: str
    from_status: RentalStatus | None = None
    note: str | None = None


@dataclass(kw_only=True, eq=False)
class Penalty:
    id: int | None = field(init=False, default=None)
    rental_id: int
    amount_minor: int
    policy_version: str


@dataclass(kw_only=True, eq=False)
class FinancialTransaction:
    id: int | None = field(init=False, default=None)
    rental_id: int
    kind: TransactionKind
    amount_minor: int
    posted_at: datetime
    actor_user_id: int
