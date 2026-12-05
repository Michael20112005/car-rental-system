from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from backend.app.application import fleet
from backend.app.domain.models import (
    Customer, FinancialTransaction, Penalty, Rental, RentalStatus, ReturnCondition, TransactionKind, User, UserRole,
)
from test_auth_api import AUTH, csrf, registration


CARS = "/api/v1/cars"
CUSTOMERS = "/api/v1/customers"
TODAY = date(2026, 5, 15)
STAMP = datetime(2026, 5, 1, 9, tzinfo=UTC)


def car_data(**values):
    return {"inventoryCode": "P04-TEST-1", "brand": "Skoda", "model": "Fabia", "carType": "HATCHBACK",
            "modelYear": 2024, "acquisitionCostMinor": 50_000_000, "baseDailyRateMinor": 130_000} | values


def add_car(client, headers, **values):
    response = client.post(CARS, headers=headers, json=car_data(**values))
    assert response.status_code == 201, response.json
    return response.json["id"]


@pytest.fixture
def client_account(api_app, demo_password):
    client = api_app.test_client()
    response = client.post(f"{AUTH}/register", headers=csrf(client), json=registration(demo_password))
    assert response.status_code == 201, response.json
    return client, {"X-CSRF-Token": response.json["csrfToken"]}


@pytest.fixture
def rental_fixture(api_app, client_account, monkeypatch):
    monkeypatch.setattr(fleet, "kyiv_today", lambda: TODAY)
    database = api_app.extensions["database"]

    def create(car_id, state, start, end, *, money=False):
        with database.transaction() as db:
            customer = db.scalars(select(Customer).join(Customer.user).where(User.email == "client@example.test")).one()
            rental = Rental(customer_id=customer.id, car_id=car_id, created_at=STAMP,
                            planned_start_date=TODAY + timedelta(days=start),
                            expected_return_date=TODAY + timedelta(days=end), status=state,
                            issued_at=STAMP + timedelta(days=5) if state == RentalStatus.ACTIVE else None,
                            model_year_snapshot=2024, acquisition_cost_minor_snapshot=50_000_000,
                            base_daily_rate_minor_snapshot=130_000, strategy_code="STANDARD", pricing_version="v1",
                            daily_rate_minor=124_800, deposit_due_minor=2_500_000)
            db.add(rental)
            db.flush()
            if money:
                db.add(Penalty(rental_id=rental.id, amount_minor=100, policy_version="fixture"))
                db.add(FinancialTransaction(rental_id=rental.id, kind=TransactionKind.DEPOSIT_RECEIVED,
                                            amount_minor=2_500_000, posted_at=STAMP, actor_user_id=customer.user_id))
            return rental.id
    return create


def test_only_admin_can_write_or_read_private_customer_data(api_app, client_account, admin_client):
    guest = api_app.test_client()
    customer, customer_headers = client_account
    admin, admin_headers = admin_client
    car_id = add_car(admin, admin_headers)
    for method, path in (("POST", CARS), ("PATCH", f"{CARS}/{car_id}"), ("GET", CUSTOMERS),
                         ("GET", f"{CUSTOMERS}/1"), ("PATCH", f"{CUSTOMERS}/1")):
        assert guest.open(path, method=method).status_code == 401
        assert customer.open(path, method=method, json={}, headers=customer_headers).status_code == 403

    with customer.session_transaction() as state:
        state["role"] = "ADMIN"
    assert customer.post(CARS, headers=customer_headers, json=car_data()).status_code == 403
    assert admin.patch(f"{CARS}/{car_id}", json={"model": "Octavia"}).status_code == 403
    assert admin.patch(f"{CUSTOMERS}/1", json={"isActive": False}).status_code == 403


def test_write_rechecks_admin_role_after_preflight(api_app, admin_client, monkeypatch):
    admin, headers = admin_client
    database = api_app.extensions["database"]
    original = database.transaction

    @contextmanager
    def transaction(*, immediate=False):
        if immediate:
            with original(immediate=True) as db:
                db.scalars(select(User)).one().role = UserRole.CUSTOMER
        with original(immediate=immediate) as db:
            yield db

    monkeypatch.setattr(database, "transaction", transaction)
    result = admin.post(CARS, headers=headers, json=car_data())
    assert result.status_code == 403 and result.json["error"]["code"] == "forbidden"
    assert api_app.test_client().get(CARS).json["total"] == 0


def test_create_edit_archive_and_visibility(api_app, admin_client):
    admin, headers = admin_client
    guest = api_app.test_client()
    response = admin.post(CARS, headers=headers, json=car_data())
    assert response.status_code == 201 and response.json["operationalStatus"] == "READY"
    car = response.json
    location = response.headers["Location"]
    public = guest.get(location).json
    assert {"operationalStatus", "inventoryCode", "acquisitionCostMinor", "archivedAt"}.isdisjoint(public)
    assert public["available"] and public["baseDailyRateMinor"] == 130_000
    assert admin.post(CARS, headers=headers, json=car_data()).status_code == 409
    patch = admin.patch(location, headers=headers, json={"model": "Scala", "baseDailyRateMinor": 120_000,
                                                        "operationalStatus": "MAINTENANCE"})
    assert patch.status_code == 200 and patch.json["model"] == "Scala" and patch.json["baseDailyRateMinor"] == 120_000
    assert not guest.get(location).json["available"]
    archived = admin.patch(location, headers=headers, json={"operationalStatus": "ARCHIVED"})
    assert archived.status_code == 200 and archived.json["archivedAt"].endswith("Z")
    assert guest.get(location).status_code == 404 and guest.get(CARS).json["total"] == 0
    assert admin.get(f"{CARS}?operationalStatus=ARCHIVED").json["items"][0]["id"] == car["id"]
    assert admin.patch(location, headers=headers, json={"operationalStatus": "READY"}).status_code == 409


@pytest.mark.parametrize(("field", "value"), [
    ("modelYear", 1899), ("modelYear", 9999), ("brand", " "), ("model", "X" * 81),
    ("acquisitionCostMinor", 0), ("baseDailyRateMinor", 99), ("acquisitionCostMinor", True),
    ("baseDailyRateMinor", 100.0), ("acquisitionCostMinor", "100"), ("baseDailyRateMinor", 10_000_001),
    ("acquisitionCostMinor", 10_000_000_001), ("operationalStatus", "ARCHIVED"), ("created_at", "invalid"),
])
def test_car_validation(admin_client, field, value):
    admin, headers = admin_client
    response = admin.post(CARS, json=car_data(**{field: value}), headers=headers)
    assert response.status_code == 422 and field in response.json["error"]["fields"]


def test_car_list_filter_pagination_and_unauthorized_admin_filter(api_app, admin_client):
    admin, headers = admin_client
    first = add_car(admin, headers, brand="Шкода")
    second = add_car(admin, headers, inventoryCode="P04-TEST-2", brand="Шкода")
    add_car(admin, headers, inventoryCode="P04-TEST-3", brand="Fiat", carType="CITY_CAR")
    guest = api_app.test_client()
    result = guest.get(CARS, query_string={"brand": "шкода", "carType": "hatchback", "modelYear": 2024,
                                          "pageSize": 1, "page": 2}).json
    assert result["total"] == 2 and result["page"] == 2 and result["pageSize"] == 1
    assert result["items"][0]["id"] == second and second > first
    assert guest.get(f"{CARS}?operationalStatus=READY").status_code == 403
    assert guest.get(f"{CARS}?pageSize=101").status_code == 422
    assert guest.get(f"{CARS}?page=1&page=2").status_code == 422


@pytest.mark.parametrize(("state", "rental_period", "requested_period", "available", "occupied"), [
    (RentalStatus.REQUESTED, (1, 3), (1, 2), True, False),
    (RentalStatus.CONFIRMED, (1, 3), (2, 4), False, False),
    (RentalStatus.CONFIRMED, (1, 3), (3, 4), True, False),
    (RentalStatus.CONFIRMED, (-1, 3), (1, 2), True, False),
    (RentalStatus.ACTIVE, (-3, -1), (1, 2), False, True),
    (RentalStatus.ACTIVE, (-1, 1), (1, 2), True, True),
])
def test_availability_uses_half_open_period_and_physical_state(api_app, admin_client, rental_fixture, state,
                                                               rental_period, requested_period, available, occupied):
    car_id = add_car(*admin_client)
    rental_fixture(car_id, state, *rental_period)
    guest = api_app.test_client()
    start, end = [(TODAY + timedelta(days=days)).isoformat() for days in requested_period]
    response = guest.get(f"{CARS}/{car_id}", query_string={"startDate": start, "endDate": end})
    assert response.status_code == 200 and response.json["available"] is available
    assert response.json["currentlyOccupied"] is occupied
    listed = guest.get(CARS, query_string={"startDate": start, "endDate": end}).json["items"][0]
    assert listed == response.json
    if occupied:
        assert guest.get(f"{CARS}/{car_id}").json["available"] is False


@pytest.mark.parametrize("params", [
    {"startDate": "2026-05-15"}, {"startDate": "2026-02-30", "endDate": "2026-05-16"},
    {"startDate": "2026-05-14", "endDate": "2026-05-16"}, {"startDate": "2026-05-15", "endDate": "2026-05-15"},
    {"startDate": "2026-05-15", "endDate": "2026-08-14"},
])
def test_catalog_rejects_invalid_period(api_app, monkeypatch, params):
    monkeypatch.setattr(fleet, "kyiv_today", lambda: TODAY)
    response = api_app.test_client().get(CARS, query_string=params)
    assert response.status_code == 422 and response.json["error"]["fields"]


def test_status_conflicts_and_historical_tariff_snapshot(api_app, admin_client, rental_fixture):
    admin, headers = admin_client
    car_id = add_car(admin, headers)
    location = f"{CARS}/{car_id}"
    rental_fixture(car_id, RentalStatus.CONFIRMED, 1, 3)
    rental_id = rental_fixture(car_id, RentalStatus.ACTIVE, -1, 2)
    for state in ("MAINTENANCE", "ARCHIVED"):
        assert admin.patch(location, headers=headers, json={"operationalStatus": state}).status_code == 409
    assert admin.patch(location, headers=headers, json={"baseDailyRateMinor": 150_000}).status_code == 200
    with api_app.extensions["database"].transaction() as db:
        active = db.get(Rental, rental_id)
        assert active.base_daily_rate_minor_snapshot == 130_000 and active.daily_rate_minor == 124_800
        active.status = RentalStatus.RETURNED
        active.returned_at = STAMP + timedelta(days=6)
        active.return_condition = ReturnCondition.GOOD
    assert admin.patch(location, headers=headers, json={"operationalStatus": "ARCHIVED"}).status_code == 409
    assert admin.patch(location, headers=headers, json={"operationalStatus": "MAINTENANCE"}).status_code == 200
    monkeypatch_date = TODAY + timedelta(days=2)
    # A new clock value lets the reservation pass without changing its historical dates.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(fleet, "kyiv_today", lambda: monkeypatch_date)
        assert admin.patch(location, headers=headers, json={"operationalStatus": "ARCHIVED"}).status_code == 200


def test_customer_search_update_deactivation_and_reactivation(api_app, admin_client, client_account, rental_fixture,
                                                              demo_password):
    admin, headers = admin_client
    customer, customer_headers = client_account
    other = api_app.test_client()
    assert other.post(f"{AUTH}/register", headers=csrf(other), json=registration(
        demo_password, email="other@example.test", fullName="Інший Профіль", phone="555-77-88")).status_code == 201
    first = admin.get(CUSTOMERS, query_string={"pageSize": 1}).json
    assert first["total"] == 2 and len(first["items"]) == 1
    customer_id = first["items"][0]["id"]
    assert admin.get(f"{CUSTOMERS}?page=2&pageSize=1").json["items"][0]["id"] != customer_id
    for term in ("кЛІЄнТ", "client@", "(380) 00"):
        result = admin.get(CUSTOMERS, query_string={"q": term}).json
        assert result["total"] == 1 and result["items"][0]["id"] == customer_id
    car_id = add_car(admin, headers)
    rental_id = rental_fixture(car_id, RentalStatus.ACTIVE, -1, 2, money=True)
    location = f"{CUSTOMERS}/{customer_id}"
    patch = admin.patch(location, headers=headers, json={"fullName": "Змінений Профіль", "address": "Нова адреса",
                                                        "phone": "555-44-33", "isActive": False})
    assert patch.status_code == 200 and patch.json["phone"] == "5554433" and patch.json["isActive"] is False
    assert admin.get(location).json == patch.json
    assert admin.get(f"{CUSTOMERS}?active=false").json["items"] == [patch.json]
    assert customer.post(f"{AUTH}/logout", headers=customer_headers).status_code == 401
    assert customer.get(f"{AUTH}/session").json["user"] is None
    assert customer.post(f"{AUTH}/login", headers=csrf(customer), json={"email": "client@example.test",
                                                                       "password": demo_password}).status_code == 401
    assert admin.patch(location, headers=headers, json={"isActive": True}).status_code == 200
    assert customer.post(f"{AUTH}/login", headers=csrf(customer), json={"email": "client@example.test",
                                                                       "password": demo_password}).status_code == 200
    with api_app.extensions["database"].transaction() as db:
        rental = db.get(Rental, rental_id)
        assert rental.customer_id == customer_id and rental.penalty is not None
        assert rental.financial_transactions[0].amount_minor == 2_500_000


@pytest.mark.parametrize(("field", "value"), [
    ("role", "ADMIN"), ("passwordHash", "dummy"), ("email", "other@example.test"), ("id", 5), ("isActive", "false"),
])
def test_customer_patch_cannot_change_protected_fields(admin_client, client_account, field, value):
    admin, headers = admin_client
    result = admin.patch(f"{CUSTOMERS}/1", headers=headers, json={field: value})
    assert result.status_code == 422 and field in result.json["error"]["fields"]
