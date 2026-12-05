from collections import Counter
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from backend.app.application.errors import ApplicationError
from backend.app.application.report_creators import FinanceReportCreator, OccupancyReportCreator, ReportCreator
from backend.app.application.reports import MAX_SAFE_INTEGER, FinanceReport, OccupancyReport, finance_metrics
from backend.app.domain.models import CarStatus, Customer, Rental, RentalStatus, ReturnCondition, TransactionKind, User, UserRole
from backend.app.persistence.transactions import Database
from test_rental_domain import START, reference_car
from test_rental_workflow import ISSUE, PAYMENTS, confirmed_rental, identity, workflow


REPORTS = "/api/v1/reports"
PERIOD = {"from": "2026-01-10", "to": "2026-01-13"}
WINDOW_START = datetime(2026, 1, 9, 22, tzinfo=UTC)
STAMP = WINDOW_START - timedelta(days=20)


@pytest.fixture
def report_admin(database):
    with database.transaction() as db:
        operator = User(email="report-admin@example.test", password_hash="fixture", role=UserRole.ADMIN, created_at=STAMP)
        client = User(email="report-client@example.test", password_hash="fixture", role=UserRole.CUSTOMER, created_at=STAMP)
        db.add_all([operator, client])
        db.flush()
        customer = Customer(user_id=client.id, full_name="Сценарій звіту", address="Тестова адреса", phone="+380000000000")
        db.add(customer)
        db.flush()
        return operator.id, customer.id


def historical_rental(car_id, customer_id, issued, returned=None, status=None):
    return Rental(customer_id=customer_id, car_id=car_id, status=status or (
                  RentalStatus.RETURNED if returned else RentalStatus.ACTIVE),
                  planned_start_date=date(2026, 1, 1), expected_return_date=date(2026, 1, 3), created_at=STAMP,
                  issued_at=issued, returned_at=returned, return_condition=ReturnCondition.GOOD if returned else None,
                  model_year_snapshot=2022, acquisition_cost_minor_snapshot=40_000_000, base_daily_rate_minor_snapshot=100_000,
                  strategy_code="STANDARD", pricing_version="v1", daily_rate_minor=92_000, deposit_due_minor=2_000_000)


def test_factory_method_creators_and_generate_use_the_product(database, report_admin):
    admin_id, _ = report_admin
    now = WINDOW_START + timedelta(days=4)
    for creator_class, product_class in ((OccupancyReportCreator, OccupancyReport), (FinanceReportCreator, FinanceReport)):
        creator = creator_class(database, lambda: now)
        product = creator.create_report()
        assert isinstance(product, product_class) and callable(product.build)
        result = creator.generate(admin_id, {"from": date(2026, 1, 10), "to": date(2026, 1, 13)})
        assert result["items"] == [] and result["asOf"] == "2026-01-13T22:00:00Z"

    calls = []

    class TestProduct:
        def build(self, db, period, cars, car_id):
            calls.append("build")
            assert db.in_transaction() and period.start == WINDOW_START and period.as_of == now
            assert cars == [] and car_id is None
            return {"test": True}

    class TestCreator(ReportCreator):
        def create_report(self):
            calls.append("create")
            return TestProduct()

    def clock():
        calls.append("clock")
        return now

    result = TestCreator(database, clock).generate(admin_id, {"from": date(2026, 1, 10), "to": date(2026, 1, 13)})
    assert result["test"] is True and calls == ["clock", "create", "build"]


def test_occupancy_uses_clipped_union_and_weighted_fleet_time(database, report_admin):
    admin_id, customer_id = report_admin
    end = WINDOW_START + timedelta(hours=72)
    with database.transaction() as db:
        first = reference_car(created_at=WINDOW_START - timedelta(days=1))
        second = reference_car(inventory_code="ARCH-2", created_at=WINDOW_START + timedelta(hours=48),
                               operational_status=CarStatus.ARCHIVED, archived_at=end)
        third = reference_car(inventory_code="NEW-3", created_at=end)
        db.add_all([first, second, third])
        db.flush()
        first_id, second_id, third_id = first.id, second.id, third.id
        db.add_all([
            historical_rental(first.id, customer_id, WINDOW_START - timedelta(hours=4), WINDOW_START + timedelta(hours=24)),
            historical_rental(first.id, customer_id, WINDOW_START + timedelta(hours=20), WINDOW_START + timedelta(hours=36)),
            historical_rental(first.id, customer_id, end, end + timedelta(hours=2)),
            historical_rental(second.id, customer_id, None, status=RentalStatus.CONFIRMED),
        ])
    creator = OccupancyReportCreator(database, lambda: end + timedelta(days=1))
    filters = {"from": date(2026, 1, 10), "to": date(2026, 1, 13)}
    report = creator.generate(admin_id, filters)
    items = {item["carId"]: item for item in report["items"]}
    assert items[first_id]["fleetHours"] == 72 and items[first_id]["occupiedHours"] == 36
    assert items[first_id]["occupancyPercent"] == 50 and not items[first_id]["currentlyOccupied"]
    assert items[second_id]["operationalStatus"] == "ARCHIVED" and items[second_id]["fleetHours"] == 24
    assert items[second_id]["occupancyPercent"] == 0 and items[third_id]["occupancyPercent"] is None
    assert report["totals"]["occupancyPercent"] == 37.5
    only_first = creator.generate(admin_id, filters | {"carId": first_id})
    assert len(only_first["items"]) == 1 and only_first["totals"]["occupancyPercent"] == 50


def test_occupancy_uses_kyiv_dst_and_current_snapshot(database, report_admin):
    admin_id, customer_id = report_admin
    dst_start = datetime(2026, 3, 28, 22, tzinfo=UTC)
    with database.transaction() as db:
        car = reference_car(created_at=dst_start, operational_status=CarStatus.MAINTENANCE)
        db.add(car)
        db.flush()
        db.add(historical_rental(car.id, customer_id, dst_start + timedelta(hours=3)))
    filters = {"from": date(2026, 3, 29), "to": date(2026, 3, 30)}
    during = OccupancyReportCreator(database, lambda: dst_start + timedelta(hours=12)).generate(admin_id, filters)
    item = during["items"][0]
    assert (item["fleetHours"], item["occupiedHours"], item["occupancyPercent"]) == (12, 9, 75)
    assert item["currentlyOccupied"] and item["operationalStatus"] == "MAINTENANCE"
    later = OccupancyReportCreator(database, lambda: dst_start + timedelta(days=2)).generate(admin_id, filters)
    assert later["totals"]["fleetHours"] == 23 and later["totals"]["occupiedHours"] == 20


@pytest.mark.parametrize(("condition", "days", "rent", "refund", "applied", "paid", "income"), [
    (ReturnCondition.GOOD, 7, 579_600, 2_000_000, 0, 0, 579_600),
    (ReturnCondition.MINOR_DAMAGE, 9, 745_200, 1_800_000, 200_000, 0, 945_200),
    (ReturnCondition.MAJOR_DAMAGE, 7, 579_600, 0, 2_000_000, 400_000, 2_979_600),
])
def test_finance_reconciles_real_settlements_and_period_balances(database, workflow, condition, days, rent, refund,
                                                               applied, paid, income):
    facade, clock, _, admin, _ = workflow
    rental_id = confirmed_rental(workflow)
    facade.issue(admin, identity(), rental_id, ISSUE)
    clock.now += timedelta(days=days)
    facade.record_return(admin, identity(), rental_id, {"condition": condition, "conditionNote": "Демо"})
    filters = {"from": START, "to": START + timedelta(days=days + 1)}
    creator = FinanceReportCreator(database, clock)
    before = creator.generate(admin, filters)["totals"]
    assert before["totalRevenueMinor"] == before["penaltyRevenueMinor"] == 0
    assert before["closingDepositBalanceMinor"] == 2_000_000
    facade.settle(admin, identity(), rental_id, PAYMENTS)
    with database.transaction() as db:
        car = db.get(Rental, rental_id).car
        car.operational_status = CarStatus.ARCHIVED
        car.archived_at = clock.now

    total = creator.generate(admin, filters)["totals"]
    assert total == {"rentalRevenueMinor": rent, "depositReceivedMinor": 2_000_000, "depositRefundedMinor": refund,
                     "depositAppliedMinor": applied, "penaltyReceivedMinor": paid, "penaltyRevenueMinor": applied + paid,
                     "totalRevenueMinor": income, "openingDepositBalanceMinor": 0, "closingDepositBalanceMinor": 0}
    boundary = START + timedelta(days=days)
    prior = creator.generate(admin, filters | {"to": boundary})["totals"]
    later = creator.generate(admin, filters | {"from": boundary})["totals"]
    assert prior["totalRevenueMinor"] == 0 and prior["closingDepositBalanceMinor"] == 2_000_000
    assert later["openingDepositBalanceMinor"] == 2_000_000 and later["depositReceivedMinor"] == 0
    assert later["totalRevenueMinor"] == income and later["closingDepositBalanceMinor"] == 0
    empty = creator.generate(admin, {"from": START + timedelta(days=1), "to": boundary})["totals"]
    assert empty["totalRevenueMinor"] == 0 and empty["depositReceivedMinor"] == 0
    assert empty["openingDepositBalanceMinor"] == empty["closingDepositBalanceMinor"] == 2_000_000
    earlier_clock = FinanceReportCreator(database, lambda: clock.now - timedelta(seconds=1))
    assert earlier_clock.generate(admin, filters)["totals"]["totalRevenueMinor"] == 0


def test_finance_safe_integer_range_checks_both_flows_and_balances():
    exact = finance_metrics(Counter({TransactionKind.RENTAL_RECEIVED: MAX_SAFE_INTEGER}), 0)
    assert exact["totalRevenueMinor"] == MAX_SAFE_INTEGER and type(exact["totalRevenueMinor"]) is int
    with pytest.raises(ApplicationError) as overflow:
        finance_metrics(Counter({TransactionKind.RENTAL_RECEIVED: MAX_SAFE_INTEGER, TransactionKind.DEPOSIT_APPLIED: 1}), 0)
    assert overflow.value.code == "report_amount_range"
    with pytest.raises(ApplicationError):
        finance_metrics(Counter({TransactionKind.DEPOSIT_REFUNDED: 1}), -MAX_SAFE_INTEGER)


def test_report_routes_use_their_creators_and_enforce_admin(api_app, admin_client, demo_password, monkeypatch):
    from test_auth_api import AUTH, csrf, registration

    guest = api_app.test_client()
    customer = api_app.test_client()
    assert customer.post(f"{AUTH}/register", headers=csrf(customer), json=registration(demo_password)).status_code == 201
    admin, _ = admin_client
    for endpoint, product_type in (("occupancy", OccupancyReport), ("finance", FinanceReport)):
        route = f"{REPORTS}/{endpoint}"
        assert guest.get(route, query_string=PERIOD).status_code == 401
        assert customer.get(route, query_string=PERIOD).status_code == 403
        creator = api_app.extensions[f"{endpoint}_report_creator"]
        original = creator.create_report
        used = []

        def spy():
            product = original()
            used.append(type(product))
            return product

        monkeypatch.setattr(creator, "create_report", spy)
        live = admin.get(route, query_string=PERIOD)
        assert live.status_code == 200 and used == [product_type]
        assert admin.get(route, query_string=PERIOD | {"carId": 9999}).status_code == 404
    with api_app.extensions["database"].transaction() as db:
        assert db.scalars(select(Rental)).all() == []


@pytest.mark.parametrize("filters", [{}, {"from": "2026-02-30", "to": "2026-03-02"},
    {"from": "2026-01-13", "to": "2026-01-12"}, {"from": "2026-01-01", "to": "2027-01-03"},
    {"from": "9998-01-01", "to": "9998-01-02"}, {"from": "0001-01-01", "to": "0001-01-02"},
    PERIOD | {"carId": 0}])
def test_reports_reject_invalid_filters(admin_client, filters):
    admin, _ = admin_client
    for endpoint in ("occupancy", "finance"):
        response = admin.get(f"{REPORTS}/{endpoint}", query_string=filters)
        assert response.status_code == 422 and response.json["error"]["code"] == "validation_error"


def test_demo_creates_workflow_history_in_separate_file_once(api_app, tmp_path):
    runner = api_app.test_cli_runner()
    default_file = api_app.extensions["database"].path
    before = default_file.read_bytes()
    target = tmp_path / "report-demo.sqlite3"
    rejected = runner.invoke(args=["seed-report-demo", "--database", str(default_file)])
    assert rejected.exit_code == 1 and "separate" in rejected.output
    args = ["seed-report-demo", "--database", str(target)]
    result = runner.invoke(args=args)
    assert result.exit_code == 0, result.output
    demo_before = target.read_bytes()
    repeated = runner.invoke(args=args)
    assert repeated.exit_code == 1 and "already exists" in repeated.output
    assert target.read_bytes() == demo_before and default_file.read_bytes() == before
    with Database(target).transaction() as db:
        rentals = db.scalars(select(Rental).order_by(Rental.id)).all()
        assert [rental.status for rental in rentals] == [RentalStatus.COMPLETED, RentalStatus.COMPLETED, RentalStatus.ACTIVE]
        assert rentals[0].penalty is not None
        assert {row.kind for row in rentals[1].financial_transactions} == {
            TransactionKind.DEPOSIT_RECEIVED, TransactionKind.DEPOSIT_REFUNDED, TransactionKind.RENTAL_RECEIVED,
        }
        assert len(rentals[2].financial_transactions) == 1


def test_report_filter_and_reading_leave_seeded_database_unchanged(api_app, admin_client):
    assert api_app.test_cli_runner().invoke(args=["seed-demo"]).exit_code == 0
    admin, _ = admin_client
    path = api_app.extensions["database"].path
    before = path.read_bytes()
    response = admin.get(f"{REPORTS}/finance", query_string=PERIOD | {"carId": 1})
    assert response.status_code == 200 and response.json["currency"] == "UAH"
    assert [item["carId"] for item in response.json["items"]] == [1]
    assert set(response.json["totals"].values()) == {0}
    assert admin.get(f"{REPORTS}/occupancy", query_string=PERIOD).status_code == 200
    assert path.read_bytes() == before
    with api_app.extensions["database"].transaction() as db:
        db.scalars(select(User)).one().is_active = False
    assert admin.get(f"{REPORTS}/finance", query_string=PERIOD).status_code == 401
