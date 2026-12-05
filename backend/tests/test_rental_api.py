from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from backend.app.domain.models import FinancialTransaction, Rental, RentalEvent, RentalStatus
from test_auth_api import AUTH, csrf, registration
from test_fleet_customers_api import CARS, CUSTOMERS, add_car
from test_rental_domain import START
from test_rental_workflow import Clock, ISSUE, PAYMENTS, agreed_rental


RENTALS = "/api/v1/rentals"


@pytest.fixture
def rental_api(api_app, admin_client, demo_password):
    clock = Clock()
    api_app.extensions["rental_facade"].clock = clock
    owner = api_app.test_client()
    result = owner.post(f"{AUTH}/register", json=registration(demo_password), headers=csrf(owner))
    assert result.status_code == 201
    client = owner, {"X-CSRF-Token": result.json["csrfToken"]}
    car_id = add_car(*admin_client, modelYear=2022, acquisitionCostMinor=40_000_000, baseDailyRateMinor=100_000)
    return clock, client, admin_client, car_id


def priced_request(car_id, days=7, start=START):
    values = agreed_rental(car_id, days=days, start=start)
    return values | {"startDate": values["startDate"].isoformat(), "endDate": values["endDate"].isoformat()}


def command(actor, url, values=None, key=None):
    client, headers = actor
    return client.post(url, headers=headers | {"Idempotency-Key": key or str(uuid4())}, json=values)


def request_rental(actor, car_id, *, start=START, days=7):
    result = command(actor, RENTALS, priced_request(car_id, days, start))
    assert result.status_code == 201, result.json
    return result.headers["Location"]


def test_quote_is_public_read_only_and_uses_current_catalog(api_app, rental_api):
    _, owner, admin, car_id = rental_api
    guest = api_app.test_client()
    args = dict(carId=car_id, startDate=START.isoformat(), endDate=(START + timedelta(days=6)).isoformat())
    result = guest.get(f"{RENTALS}/quote", query_string=args)
    assert result.status_code == 200 and result.json == {
        "available": True, "days": 6, "strategy": "STANDARD", "dailyRateMinor": 92_000, "plannedRentalMinor": 552_000,
        "depositDueMinor": 2_000_000, "currency": "UAH",
    }
    assert guest.get(f"{RENTALS}/quote", query_string=args | {"endDate": START.isoformat()}).status_code == 422
    assert guest.get(f"{RENTALS}/quote", query_string={"carId": car_id}).status_code == 422
    assert owner[0].get(RENTALS).json["total"] == 0
    assert admin[0].patch(f"{CARS}/{car_id}", headers=admin[1], json={"baseDailyRateMinor": 120_000}).status_code == 200
    stale = command(owner, RENTALS, priced_request(car_id))
    assert stale.status_code == 409 and stale.json["error"]["code"] == "quote_changed"
    assert owner[0].get(RENTALS).json["total"] == 0
    assert admin[0].patch(f"{CARS}/{car_id}", headers=admin[1], json={"operationalStatus": "ARCHIVED"}).status_code == 200
    assert guest.get(f"{RENTALS}/quote", query_string=args).status_code == 404
    assert admin[0].get(f"{RENTALS}/quote", query_string=args).json["available"] is False


def test_http_financial_workflow_preserves_snapshots_and_all_receipts(api_app, rental_api):
    clock, owner, admin, car_id = rental_api
    request_key = str(uuid4())
    original = command(owner, RENTALS, priced_request(car_id), request_key)
    assert original.status_code == 201 and original.json["status"] == "REQUESTED"
    rental = original.headers["Location"]
    assert owner[0].get(rental).json["availableActions"] == ["cancel"]
    not_issued = command(admin, f"{rental}/return", {"condition": "GOOD"})
    assert not_issued.status_code == 409 and not_issued.json["error"]["code"] == "invalid_transition"
    assert admin[0].patch(f"{CARS}/{car_id}", headers=admin[1], json={"acquisitionCostMinor": 60_000_000,
                                                                    "baseDailyRateMinor": 150_000}).status_code == 200
    assert command(admin, f"{rental}/confirm").json["status"] == "CONFIRMED"
    no_deposit = command(admin, f"{rental}/issue", ISSUE | {"depositReceived": False})
    assert no_deposit.status_code == 409 and no_deposit.json["error"]["code"] == "payment_confirmation_required"
    assert owner[0].get(f"{rental}/deposit").json["receivedAt"] is None
    issue_key = str(uuid4())
    issued = command(admin, f"{rental}/issue", ISSUE, issue_key)
    assert issued.status_code == 200 and issued.json["status"] == "ACTIVE"
    assert owner[0].get(f"{rental}/deposit").json["receivedMinor"] == 2_000_000
    clock.now += timedelta(days=9)
    current = owner[0].get(rental).json
    assert current["overdueDays"] == 2 and current["isOverdue"]
    blocked = command(owner, RENTALS, priced_request(car_id, start=START + timedelta(days=9)))
    assert blocked.status_code == 409 and blocked.json["error"]["code"] == "car_unavailable"
    missing_description = command(admin, f"{rental}/return", {"condition": "MINOR_DAMAGE"})
    assert missing_description.status_code == 422 and "conditionNote" in missing_description.json["error"]["fields"]
    returned = command(admin, f"{rental}/return", {"condition": "MINOR_DAMAGE", "conditionNote": "Подряпина"})
    assert returned.status_code == 200 and returned.json["status"] == "RETURNED"
    assert admin[0].get(f"{CARS}/{car_id}").json["operationalStatus"] == "MAINTENANCE"
    penalty = owner[0].get(f"{rental}/penalty").json["penalty"]
    assert penalty["amountMinor"] == penalty["balanceMinor"] == 200_000
    detail = owner[0].get(rental).json
    assert detail["dailyRateMinor"] == 82_800 and detail["settlement"]["rentalPaymentMinor"] == 745_200
    assert detail["settlement"]["rentalReceivedMinor"] == 0
    assert command(admin, f"{rental}/settle", {"rentalPaymentReceived": True}).status_code == 409

    settled = command(admin, f"{rental}/settle", {"rentalPaymentReceived": True, "depositRefunded": True})
    assert settled.status_code == 200 and settled.json["status"] == "COMPLETED"
    balance = owner[0].get(f"{rental}/deposit").json
    assert (balance["balanceMinor"], balance["refundedMinor"], balance["appliedMinor"]) == (0, 1_800_000, 200_000)
    assert balance["appliedAt"].endswith("Z") and balance["refundedAt"].endswith("Z")
    penalty = owner[0].get(f"{rental}/penalty").json["penalty"]
    assert penalty["paidMinor"] == 200_000 and penalty["balanceMinor"] == 0
    after = owner[0].get(rental).json
    assert [event["action"] for event in after["events"]] == ["REQUEST", "CONFIRM", "ISSUE", "RETURN", "SETTLE"]
    assert after["availableActions"] == [] and after["settlement"]["rentalReceivedMinor"] == 745_200
    assert {"actorUserId", "requestHash", "idempotencyKey"}.isdisjoint(after["events"][0])
    assert "customerId" not in after and "acquisitionCostMinor" not in after["car"]

    replay = command(owner, RENTALS, priced_request(car_id), request_key.upper())
    assert replay.status_code == 201 and replay.json == original.json and replay.headers["Location"] == rental
    assert command(admin, f"{rental}/issue", ISSUE | {"conditionNote": "  Виконано огляд  "}, issue_key).json == issued.json
    changed = command(admin, f"{rental}/issue", ISSUE | {"conditionNote": "Інший опис"}, issue_key)
    assert changed.status_code == 409 and changed.json["error"]["code"] == "idempotency_conflict"
    with api_app.extensions["database"].transaction() as db:
        assert db.scalar(select(func.count()).select_from(FinancialTransaction)) == 4


def test_repeated_inquiries_owner_visibility_filters_and_cancellation(api_app, rental_api, demo_password):
    _, owner, admin, car_id = rental_api
    other = api_app.test_client()
    result = other.post(f"{AUTH}/register", headers=csrf(other), json=registration(demo_password, email="other-rental@example.test"))
    assert result.status_code == 201
    other_actor = other, {"X-CSRF-Token": result.json["csrfToken"]}
    first, second = (request_rental(owner, car_id) for _ in range(2))
    third = request_rental(other_actor, car_id)
    assert len({first, second, third}) == 3
    for path in (first, f"{first}/deposit", f"{first}/penalty"):
        assert other.get(path).status_code == 404
    assert command(other_actor, f"{first}/cancel", {"reason": "Тест"}).status_code == 404
    assert command(owner, f"{first}/confirm").status_code == 403
    assert command(admin, RENTALS, priced_request(car_id)).status_code == 403
    own_list = owner[0].get(f"{RENTALS}?pageSize=1").json
    assert own_list["total"] == 2 and len(own_list["items"]) == 1
    assert owner[0].get(f"{RENTALS}?carId={car_id}").status_code == 403
    assert admin[0].get(f"{RENTALS}?carId={car_id}&status=REQUESTED").json["total"] == 3

    assert command(admin, f"{first}/confirm").status_code == 200
    assert command(admin, f"{second}/confirm").status_code == 409
    key = str(uuid4())
    assert command(owner, f"{first}/cancel", {"reason": "Зміна планів"}, key).status_code == 200
    assert owner[0].get(first).json["events"][-1]["note"] == "Зміна планів"
    assert owner[0].get(f"{first}/deposit").json["balanceMinor"] == 0
    assert command(owner, f"{second}/cancel", {"reason": "Зміна планів"}, key).json["error"]["code"] == "idempotency_conflict"
    assert command(admin, f"{second}/confirm").status_code == 200


def test_expired_reservation_releases_calendar_and_inactive_customer_cannot_book(rental_api):
    clock, owner, admin, car_id = rental_api
    expired = request_rental(owner, car_id)
    assert command(admin, f"{expired}/confirm").status_code == 200
    clock.now += timedelta(days=1)
    detail = owner[0].get(expired).json
    assert detail["availableActions"] == ["cancel"] and detail["warnings"][0]["code"] == "pickup_missed"
    assert command(admin, f"{expired}/issue", ISSUE).json["error"]["code"] == "pickup_missed"
    current = request_rental(owner, car_id, start=START + timedelta(days=1))
    customer = admin[0].get(CUSTOMERS).json["items"][0]
    assert admin[0].patch(f"{CUSTOMERS}/{customer['id']}", headers=admin[1], json={"isActive": False}).status_code == 200
    assert command(admin, f"{current}/confirm").json["error"]["code"] == "customer_inactive"
    assert command(owner, RENTALS, priced_request(car_id, start=START + timedelta(days=1))).status_code == 401
    assert command(admin, f"{current}/cancel", {"reason": "Обліковий запис вимкнено"}).status_code == 200


def test_idempotency_key_csrf_and_immutable_payload_validation(api_app, rental_api):
    _, owner, admin, car_id = rental_api
    body = priced_request(car_id)
    assert owner[0].post(RENTALS, headers=owner[1], json=body).status_code == 422
    invalid = command(owner, RENTALS, body, "not-a-uuid")
    assert invalid.status_code == 422 and "Idempotency-Key" in invalid.json["error"]["fields"]
    assert owner[0].post(RENTALS, json=body, headers={"Idempotency-Key": str(uuid4())}).status_code == 403
    assert api_app.test_client().post(RENTALS, json=body).status_code == 401
    for field in ("customerId", "status", "dailyRateMinor", "depositDueMinor", "issuedAt"):
        response = command(owner, RENTALS, body | {field: 10})
        assert response.status_code == 422 and field in response.json["error"]["fields"]
    rental = request_rental(owner, car_id)
    csrf_valid = admin[1] | {"Idempotency-Key": str(uuid4())}
    assert admin[0].post(f"{rental}/confirm", headers=csrf_valid, data="{", content_type="application/json").status_code == 400
    assert admin[0].post(f"{rental}/confirm", headers=csrf_valid, data="{}", content_type="text/plain").status_code == 415
    assert command(admin, f"{rental}/confirm").status_code == 200
    assert command(admin, f"{rental}/issue", ISSUE | {"depositReceived": 1}).status_code == 422
    assert command(admin, f"{rental}/issue", ISSUE | {"issuedAt": "2000-01-01T00:00:00Z"}).status_code == 422


def test_concurrent_financial_retries_create_one_receipt(api_app, rental_api, demo_password):
    _, owner, admin, car_id = rental_api
    rental = request_rental(owner, car_id)
    assert command(admin, f"{rental}/confirm").status_code == 200
    assert command(admin, f"{rental}/issue", ISSUE).status_code == 200
    assert command(admin, f"{rental}/return", {"condition": "GOOD"}).status_code == 200
    other = api_app.test_client()
    login = other.post(f"{AUTH}/login", json={"email": "admin@example.test", "password": demo_password}, headers=csrf(other))
    assert login.status_code == 200
    other_admin = other, {"X-CSRF-Token": login.json["csrfToken"]}
    key = str(uuid4())
    barrier = Barrier(2, timeout=5)

    def settle(actor):
        barrier.wait()
        return command(actor, f"{rental}/settle", PAYMENTS, key)

    with ThreadPoolExecutor(2) as executor:
        first, second = executor.map(settle, (admin, other_admin))
    assert first.status_code == second.status_code == 200 and first.json == second.json
    assert first.json["status"] == "COMPLETED"
    with api_app.extensions["database"].transaction() as db:
        assert db.scalar(select(func.count()).select_from(Rental).where(Rental.status == RentalStatus.COMPLETED)) == 1
        assert db.scalar(select(func.count()).select_from(RentalEvent)) == 5
        assert db.scalar(select(func.count()).select_from(FinancialTransaction)) == 3
