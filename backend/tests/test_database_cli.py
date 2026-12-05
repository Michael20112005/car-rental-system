from datetime import UTC, datetime
from secrets import token_urlsafe

import pytest
from sqlalchemy import select
from werkzeug.security import check_password_hash

from backend.app import create_app
from backend.app.domain.models import Car, CarStatus, Customer, User, UserRole


def test_init_cli_preserves_data_on_repeat_and_reports_path(app):
    runner = app.test_cli_runner()
    database = app.extensions["database"]
    for command in ("init-db", "seed-demo", "init-db"):
        result = runner.invoke(args=[command])
        assert result.exit_code == 0, result.output
        if command == "init-db":
            assert str(database.path) in result.output
    with database.transaction() as session:
        assert len(session.scalars(select(Car)).all()) == 6


def test_init_cli_reports_invalid_parent(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("existing", encoding="utf-8")
    app = create_app({"DATABASE_PATH": blocker / "local.sqlite3"})
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 1
    assert "Could not initialize" in result.output
    assert blocker.read_text(encoding="utf-8") == "existing"


@pytest.mark.parametrize("arguments", [["seed-demo"], ["create-admin", "--email", "admin@example.test"]])
def test_cli_commands_require_initialized_file(app, arguments):
    result = app.test_cli_runner().invoke(args=arguments)
    assert result.exit_code == 1
    assert "Run init-db first" in result.output
    assert not app.extensions["database"].path.exists()


def test_seed_only_adds_missing_cars_without_overwriting_inventory(app, database):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["seed-demo"])
    assert first.exit_code == 0 and "added 6" in first.output
    with database.transaction() as session:
        cars = session.scalars(select(Car)).all()
        assert len(cars) == 6
        for field in ("brand", "model", "car_type", "model_year", "acquisition_cost_minor", "base_daily_rate_minor"):
            assert len({getattr(car, field) for car in cars}) == 6
        assert {car.operational_status for car in cars} == set(CarStatus)
        car = session.scalar(select(Car).where(Car.inventory_code == "DEMO-P03-01"))
        car.base_daily_rate_minor = 150_000
        session.add(Car(inventory_code="LOCAL-01", brand="Mazda", model="3", car_type="SEDAN", model_year=2018,
                        acquisition_cost_minor=42_000_000, base_daily_rate_minor=100_000,
                        created_at=datetime(2026, 5, 15, tzinfo=UTC)))

    repeated = runner.invoke(args=["seed-demo"])
    assert repeated.exit_code == 0 and "added 0" in repeated.output and "kept 6" in repeated.output
    with database.transaction() as session:
        cars = {car.inventory_code: car.base_daily_rate_minor for car in session.scalars(select(Car))}
        assert len(cars) == 7
        assert cars["DEMO-P03-01"] == 150_000 and cars["LOCAL-01"] == 100_000


def test_create_admin_normalizes_email_hashes_password_and_rejects_duplicate(app, database):
    runner = app.test_cli_runner()
    password = token_urlsafe(18)
    first = runner.invoke(args=["create-admin", "--email", " Admin@Example.Test "], input=f"{password}\n{password}\n")
    assert first.exit_code == 0, first.output
    assert password not in first.output

    duplicate = runner.invoke(args=["create-admin", "--email", "admin@example.test"], input=f"{password}\n{password}\n")
    assert duplicate.exit_code == 1 and "already registered" in duplicate.output
    assert password not in duplicate.output
    with database.transaction() as session:
        admin = session.scalars(select(User)).one()
        assert admin.email == "admin@example.test" and admin.role is UserRole.ADMIN
        assert admin.password_hash.startswith("scrypt:") and check_password_hash(admin.password_hash, password)
        assert session.scalar(select(Customer)) is None


def test_create_admin_rejects_invalid_email_and_short_password(app, database):
    runner = app.test_cli_runner()
    invalid_email = runner.invoke(args=["create-admin", "--email", "bad-address"])
    assert invalid_email.exit_code == 2 and "valid email" in invalid_email.output
    short_password = runner.invoke(args=["create-admin", "--email", "admin@example.test"], input="short\nshort\n")
    assert short_password.exit_code == 1 and "12–256" in short_password.output
    with database.transaction() as session:
        assert session.scalar(select(User)) is None
