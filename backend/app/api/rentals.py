import json
from hashlib import sha256
from uuid import UUID

from flask import Blueprint, current_app, request, session, url_for

from ..application import access, rental_queries
from ..application.errors import ApplicationError
from ..application.rental_facade import CommandIdentity, RentalFacade
from ..domain.models import RentalStatus, ReturnCondition, UserRole
from ..domain.money import MAX_MONEY_MINOR
from .rental_views import deposit_json, penalty_json, quote_json, receipt_json, settlement_json, summary_json, utc_text
from .security import admin_write, api_database, require_session_configuration, session_user
from .validation import PAGINATION, integer_field, iso_date, json_boolean, payload, query, text_field


rentals_api = Blueprint("rentals", __name__, url_prefix="/rentals")
QUOTE_FIELDS = {"carId": integer_field(1, access.MAX_SQLITE_ID, from_query=True), "startDate": iso_date, "endDate": iso_date}
REQUEST_FIELDS = QUOTE_FIELDS | {
    "carId": integer_field(1, access.MAX_SQLITE_ID),
    "expectedRentalMinor": integer_field(1, MAX_MONEY_MINOR),
    "expectedDepositMinor": integer_field(1, MAX_MONEY_MINOR),
}
PAYMENT_FIELDS = {name: json_boolean for name in ("rentalPaymentReceived", "depositRefunded", "penaltyPaymentReceived")}


def rental_status(value: str) -> RentalStatus:
    try:
        return RentalStatus(value)
    except ValueError:
        raise ValueError("Вкажіть допустимий стан угоди.") from None


def return_condition(value: object) -> ReturnCondition:
    try:
        return ReturnCondition(value)
    except (ValueError, TypeError):
        raise ValueError("Виберіть GOOD, MINOR_DAMAGE або MAJOR_DAMAGE.") from None


def optional_note(value: object) -> str | None:
    if value is None or (isinstance(value, str) and len(value) <= 500 and not value.strip()):
        return None
    return text_field(500)(value)


def facade() -> RentalFacade:
    return current_app.extensions["rental_facade"]


def command_identity(values: dict) -> CommandIdentity:
    raw = request.headers.get("Idempotency-Key", "")
    try:
        key = str(UUID(raw))
        if key != raw.lower():
            raise ValueError
    except ValueError:
        raise ApplicationError("validation_error", "Вкажіть ключ повтору у форматі UUID.",
                               {"Idempotency-Key": "Обов’язковий UUID."}) from None
    command = {"method": request.method, "route": request.url_rule.rule, "resource": request.view_args,
               "payload": values}
    canonical = json.dumps(command, sort_keys=True, separators=(",", ":"), default=lambda value: value.isoformat())
    return CommandIdentity(key, sha256(canonical.encode("utf-8")).hexdigest())


def invoke(command, values: dict, *args):
    try:
        return command(session.get("user_id"), command_identity(values), *args)
    except ApplicationError as error:
        if error.code == "authentication_required":
            session.clear()
        raise


@rentals_api.before_request
def require_login_for_private_reads():
    if request.method in {"GET", "HEAD"} and request.endpoint != "api.rentals.get_quote":
        require_session_configuration()
        if "user_id" not in session:
            access.require_active(None)


@rentals_api.get("/quote")
def get_quote():
    values = query(QUOTE_FIELDS)
    missing = QUOTE_FIELDS.keys() - values.keys()
    if missing:
        raise ApplicationError("validation_error", "Заповніть параметри розрахунку.",
                               {field: "Обов’язковий параметр." for field in missing})
    with api_database().transaction() as db:
        available, quote = facade().quote(db, session_user(db), values["carId"], values["startDate"], values["endDate"])
        return quote_json(available, quote)


@rentals_api.post("")
def create_rental():
    values = payload(REQUEST_FIELDS)
    receipt = invoke(facade().request, values, values)
    return receipt_json(receipt), 201, {"Location": url_for("api.rentals.get_rental", rental_id=receipt.rental_id)}


@rentals_api.get("")
def get_rentals():
    filters = query(PAGINATION | {"status": rental_status, "customerId": QUOTE_FIELDS["carId"],
                                  "carId": QUOTE_FIELDS["carId"]})
    with api_database().transaction() as db:
        actor = access.require_active(session_user(db))
        rentals, page, page_size, total = rental_queries.list_rentals(db, actor, filters)
        return {"items": [summary_json(r, admin=actor.role == UserRole.ADMIN) for r in rentals],
                "page": page, "pageSize": page_size, "total": total}


@rentals_api.get("/<int:rental_id>")
def get_rental(rental_id):
    with api_database().transaction() as db:
        actor = access.require_active(session_user(db))
        rental = rental_queries.rental_for_actor(db, actor, rental_id)
        today = facade().today()
        actions, warnings = rental_queries.actions_and_warnings(db, actor, rental, today)
        overdue = rental.overdue_days(today)
        result = summary_json(rental, admin=actor.role == UserRole.ADMIN)
        result.update(events=[{"id": event.id, "action": event.action, "fromStatus": event.from_status,
                               "toStatus": event.to_status, "recordedAt": utc_text(event.recorded_at), "note": event.note}
                              for event in rental.events],
                      overdueDays=overdue, isOverdue=bool(overdue and rental.status == RentalStatus.ACTIVE),
                      issueConditionNote=rental.issue_condition_note, returnCondition=rental.return_condition,
                      returnConditionNote=rental.return_condition_note, availableActions=actions, warnings=warnings,
                      settlement=settlement_json(rental, facade().settlement))
        return result


@rentals_api.post("/<int:rental_id>/confirm")
@admin_write
def confirm(rental_id):
    values = payload({}) if request.get_data() else {}
    return receipt_json(invoke(facade().confirm, values, rental_id))


@rentals_api.post("/<int:rental_id>/cancel")
def cancel(rental_id):
    values = payload({"reason": text_field(500)})
    return receipt_json(invoke(facade().cancel, values, rental_id, values["reason"]))


@rentals_api.post("/<int:rental_id>/issue")
@admin_write
def issue(rental_id):
    values = payload({"conditionNote": text_field(500), "depositReceived": json_boolean})
    return receipt_json(invoke(facade().issue, values, rental_id, values))


@rentals_api.post("/<int:rental_id>/return")
@admin_write
def record_return(rental_id):
    values = payload({"condition": return_condition, "conditionNote": optional_note}, optional=("conditionNote",))
    values.setdefault("conditionNote", None)
    if values["condition"] != ReturnCondition.GOOD and values["conditionNote"] is None:
        raise ApplicationError("validation_error", "Опишіть пошкодження автомобіля.", {"conditionNote": "Обов’язкове поле."})
    return receipt_json(invoke(facade().record_return, values, rental_id, values))


@rentals_api.post("/<int:rental_id>/settle")
@admin_write
def settle(rental_id):
    values = dict.fromkeys(PAYMENT_FIELDS, False) | payload(PAYMENT_FIELDS, optional=PAYMENT_FIELDS)
    return receipt_json(invoke(facade().settle, values, rental_id, values))


@rentals_api.get("/<int:rental_id>/deposit")
def deposit(rental_id):
    with api_database().transaction() as db:
        return deposit_json(rental_queries.rental_for_actor(db, session_user(db), rental_id))


@rentals_api.get("/<int:rental_id>/penalty")
def penalty(rental_id):
    with api_database().transaction() as db:
        return penalty_json(rental_queries.rental_for_actor(db, session_user(db), rental_id))
