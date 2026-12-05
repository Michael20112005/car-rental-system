from datetime import UTC, date, datetime, time, timedelta
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4
from zoneinfo import ZoneInfo

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from .application.errors import ApplicationError
from .application.rental_facade import CommandIdentity, RentalFacade
from .demo import demo_cars
from .domain.models import Customer, ReturnCondition, User, UserRole, kyiv_date
from .persistence.transactions import Database


def identity() -> CommandIdentity:
    key = str(uuid4())
    return CommandIdentity(key, sha256(key.encode()).hexdigest())


def populate_report_demo(database: Database, today: date) -> None:
    zone = ZoneInfo("Europe/Kyiv")

    def at(offset: int) -> datetime:
        return datetime.combine(today + timedelta(days=offset), time(10), zone).astimezone(UTC)

    stamp = at(-16)
    with database.transaction(immediate=True) as db:
        operator = User(email="report-operator@example.test", role=UserRole.ADMIN, created_at=stamp,
                        password_hash=generate_password_hash(token_urlsafe(32), method="scrypt"))
        client = User(email="report-customer@example.test", role=UserRole.CUSTOMER, created_at=stamp,
                      password_hash=generate_password_hash(token_urlsafe(32), method="scrypt"))
        cars = demo_cars(stamp)
        db.add_all([operator, client, *cars])
        db.flush()
        db.add(Customer(user_id=client.id, full_name="Навчальний Клієнт", address="Навчальна адреса", phone="+380000000000"))
        operator_id, client_id, car_ids = operator.id, client.id, [car.id for car in cars[:3]]

    for car_id, start, days, returned, condition in (
        (car_ids[0], -13, 7, -4, ReturnCondition.MINOR_DAMAGE),
        (car_ids[1], -10, 3, -8, ReturnCondition.GOOD),
        (car_ids[2], -2, 5, None, None),
    ):
        now = at(start)
        facade = RentalFacade(database, clock=lambda: now)
        first, last = kyiv_date(now), kyiv_date(now) + timedelta(days=days)
        with database.transaction() as db:
            _, quote = facade.quote(db, None, car_id, first, last)
        receipt = facade.request(client_id, identity(), {"carId": car_id, "startDate": first, "endDate": last,
                                                        "expectedRentalMinor": quote.planned_rental_minor,
                                                        "expectedDepositMinor": quote.deposit_due_minor})
        rental_id = receipt.rental_id
        facade.confirm(operator_id, identity(), rental_id)
        facade.issue(operator_id, identity(), rental_id, {"conditionNote": "Навчальна видача", "depositReceived": True})
        if returned is not None:
            now = at(returned)
            facade.record_return(operator_id, identity(), rental_id,
                                 {"condition": condition, "conditionNote": "Навчальний огляд"})
            facade.settle(operator_id, identity(), rental_id,
                          {"rentalPaymentReceived": True, "depositRefunded": True, "penaltyPaymentReceived": True})

    with database.transaction(immediate=True) as db:
        db.get(User, operator_id).is_active = False
        db.get(User, client_id).is_active = False


@click.command("seed-report-demo")
@click.option("--database", "path", required=True, type=click.Path(dir_okay=False, path_type=Path),
              help="Path to a new, separate SQLite file.")
@with_appcontext
def seed_report_demo(path: Path) -> None:
    """Build a new report demo database using the rental workflow."""
    path = path.expanduser().resolve()
    if path == current_app.extensions["database"].path or path == Path(current_app.instance_path, "car-rental.sqlite3"):
        raise click.ClickException("Choose a file separate from the normal application database.")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=False)
    except FileExistsError:
        raise click.ClickException("The target file already exists. Use it or choose a new path.") from None
    except OSError as error:
        raise click.ClickException(f"Could not create the demo file ({type(error).__name__}).") from error

    try:
        database = Database(path)
        database.initialize()
        today = kyiv_date(datetime.now(UTC))
        populate_report_demo(database, today)
    except (OSError, SQLAlchemyError, ApplicationError) as error:
        path.unlink(missing_ok=True)
        raise click.ClickException(f"Could not prepare demo data ({type(error).__name__}).") from error
    click.echo(f"Report demo database: {path}")
    click.echo(f"Suggested date range: from={today - timedelta(days=16)} to={today + timedelta(days=1)}")
