from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.models import Rental, RentalAction, RentalEvent, RentalStatus, User, kyiv_date
from ..domain.penalties import PenaltyPolicy
from ..domain.pricing import PRICING_VERSION, PricingService, Quote
from ..domain.rental_states import InvalidTransition
from ..persistence.transactions import Database
from . import access, fleet
from .errors import ApplicationError
from .handover import HandoverService, booking_problem
from .rental_queries import customer_profile, rental_for_actor
from .settlement import SettlementService


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class CommandIdentity:
    key: str
    fingerprint: str


@dataclass(frozen=True)
class Receipt:
    rental_id: int
    event_id: int
    status: RentalStatus
    recorded_at: datetime

    @classmethod
    def from_event(cls, event: RentalEvent) -> "Receipt":
        return cls(event.rental_id, event.id, event.to_status, event.recorded_at)


class RentalFacade:
    def __init__(self, database: Database, clock: Callable[[], datetime] = utc_now):
        self.database = database
        self.clock = clock
        self.pricing = PricingService()
        self.settlement = SettlementService()
        self.handover = HandoverService(self.settlement, PenaltyPolicy())

    def quote(self, db: Session, actor: User | None, car_id: int, start: date, end: date) -> tuple[bool, Quote]:
        car, available, _ = fleet.car_details(db, actor, car_id, {"startDate": start, "endDate": end},
                                              today=self.today())
        return available, self.pricing.quote(car, start, end)

    def today(self) -> date:
        return kyiv_date(self.clock())

    def request(self, user_id: int, identity: CommandIdentity, values: dict) -> Receipt:
        return self._execute(user_id, identity, RentalAction.REQUEST, None, values)

    def confirm(self, user_id: int, identity: CommandIdentity, rental_id: int) -> Receipt:
        return self._execute(user_id, identity, RentalAction.CONFIRM, rental_id, {})

    def cancel(self, user_id: int, identity: CommandIdentity, rental_id: int, reason: str) -> Receipt:
        return self._execute(user_id, identity, RentalAction.CANCEL, rental_id, {"reason": reason})

    def issue(self, user_id: int, identity: CommandIdentity, rental_id: int, values: dict) -> Receipt:
        return self._execute(user_id, identity, RentalAction.ISSUE, rental_id, values)

    def record_return(self, user_id: int, identity: CommandIdentity, rental_id: int, values: dict) -> Receipt:
        return self._execute(user_id, identity, RentalAction.RETURN, rental_id, values)

    def settle(self, user_id: int, identity: CommandIdentity, rental_id: int, values: dict) -> Receipt:
        return self._execute(user_id, identity, RentalAction.SETTLE, rental_id, values)

    def _execute(self, user_id, identity, action, rental_id, values) -> Receipt:
        with self.database.transaction(immediate=True) as db:
            actor = access.require_active(access.current_user(db, user_id))
            if action not in (RentalAction.REQUEST, RentalAction.CANCEL):
                access.require_admin(actor)
            profile = customer_profile(db, actor) if action == RentalAction.REQUEST else None
            rental = rental_for_actor(db, actor, rental_id) if rental_id is not None else None

            event = db.scalar(select(RentalEvent).where(RentalEvent.actor_user_id == actor.id,
                                                       RentalEvent.idempotency_key == identity.key))
            if event is not None:
                rental_for_actor(db, actor, event.rental_id)
                if event.request_hash != identity.fingerprint or event.action != action or (
                    rental_id is not None and event.rental_id != rental_id
                ):
                    raise ApplicationError("idempotency_conflict", "Ключ повтору вже використано для іншої команди.")
                return Receipt.from_event(event)

            now = self.clock().astimezone(UTC).replace(microsecond=0)
            previous = rental.status if rental is not None else None
            if action == RentalAction.REQUEST:
                rental = self._create_request(db, actor, profile.id, values, now)
            else:
                try:
                    rental.state.require_action(action)
                    self._apply(db, actor.id, rental, action, values, now)
                except InvalidTransition as error:
                    raise ApplicationError("invalid_transition", str(error)) from error

            db.flush()
            event = RentalEvent(rental_id=rental.id, actor_user_id=actor.id, action=action,
                                from_status=previous, to_status=rental.status, recorded_at=now,
                                note=values.get("reason"), idempotency_key=identity.key,
                                request_hash=identity.fingerprint)
            db.add(event)
            db.flush()
            return Receipt.from_event(event)

    def _create_request(self, db: Session, actor: User, customer_id: int, values: dict, now: datetime) -> Rental:
        start, end = values["startDate"], values["endDate"]
        car, available, _ = fleet.car_details(db, actor, values["carId"], {"startDate": start, "endDate": end},
                                              today=kyiv_date(now))
        if not available:
            raise ApplicationError("car_unavailable", "Автомобіль недоступний на вказаний період.")
        quote = self.pricing.quote(car, start, end)
        if (values["expectedRentalMinor"], values["expectedDepositMinor"]) != (
            quote.planned_rental_minor, quote.deposit_due_minor
        ):
            raise ApplicationError("quote_changed", "Вартість змінилася. Отримайте новий розрахунок.")
        rental = Rental(customer_id=customer_id, car_id=car.id, planned_start_date=start,
                        expected_return_date=end, created_at=now, model_year_snapshot=car.model_year,
                        acquisition_cost_minor_snapshot=car.acquisition_cost_minor,
                        base_daily_rate_minor_snapshot=car.base_daily_rate_minor, strategy_code=quote.strategy_code,
                        pricing_version=PRICING_VERSION, daily_rate_minor=quote.daily_rate_minor,
                        deposit_due_minor=quote.deposit_due_minor)
        db.add(rental)
        return rental

    def _apply(self, db: Session, actor_id: int, rental: Rental, action: RentalAction, values: dict, now: datetime) -> None:
        match action:
            case RentalAction.CONFIRM:
                problem = booking_problem(db, rental, kyiv_date(now))
                if problem:
                    raise problem
                rental.confirm()
            case RentalAction.CANCEL:
                rental.cancel()
            case RentalAction.ISSUE:
                self.handover.issue(db, rental, actor_id, now, values["conditionNote"], values["depositReceived"])
            case RentalAction.RETURN:
                self.handover.record_return(db, rental, now, values["condition"], values.get("conditionNote"))
            case RentalAction.SETTLE:
                self.settlement.settle(db, rental, actor_id, now, values)
