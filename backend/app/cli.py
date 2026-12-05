from datetime import UTC, datetime

import click
from flask import Flask, current_app
from flask.cli import with_appcontext
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from .demo import demo_cars
from .domain.credentials import normalize_email, validate_new_password
from .domain.models import Car, User, UserRole
from .persistence.transactions import Database
from .report_demo import seed_report_demo


def register_commands(app: Flask) -> None:
    app.cli.add_command(init_db)
    app.cli.add_command(create_admin)
    app.cli.add_command(seed_demo)
    app.cli.add_command(seed_report_demo)


def initialized_database() -> Database:
    database = current_app.extensions["database"]
    if not database.path.is_file():
        raise click.ClickException(f"Database file is missing at {database.path}. Run init-db first.")
    return database


@click.command("init-db")
@with_appcontext
def init_db() -> None:
    """Create the SQLite schema while preserving existing rows."""
    database = current_app.extensions["database"]
    try:
        database.initialize()
    except (OSError, SQLAlchemyError) as error:
        raise click.ClickException(f"Could not initialize {database.path} ({type(error).__name__}).") from error
    click.echo(f"Database initialized: {database.path}")


@click.command("create-admin")
@click.option("--email", required=True, help="Email address for the local administrator.")
@with_appcontext
def create_admin(email: str) -> None:
    """Create a local administrator and prompt for a hidden password."""
    try:
        email = normalize_email(email)
    except ValueError:
        raise click.BadParameter("Enter a valid email address.", param_hint="--email")

    database = initialized_database()
    password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
    try:
        validate_new_password(password)
    except ValueError:
        raise click.ClickException("Use a password of 12–256 characters with at least one non-whitespace character.")
    password_hash = generate_password_hash(password, method="scrypt")

    try:
        with database.transaction(immediate=True) as session:
            if session.scalar(select(User.id).where(User.email == email)) is not None:
                raise click.ClickException("This email address is already registered.")
            session.add(User(email=email, password_hash=password_hash, role=UserRole.ADMIN,
                             created_at=datetime.now(UTC).replace(microsecond=0)))
    except SQLAlchemyError as error:
        raise click.ClickException(f"Could not save the administrator in {database.path}. Check the database schema.") from error
    click.echo("Administrator created.")


@click.command("seed-demo")
@with_appcontext
def seed_demo() -> None:
    """Insert missing demo cars, preserving existing entries."""
    database = initialized_database()
    cars = demo_cars(datetime.now(UTC).replace(microsecond=0))
    codes = [car.inventory_code for car in cars]
    try:
        with database.transaction(immediate=True) as session:
            existing = set(session.scalars(select(Car.inventory_code).where(Car.inventory_code.in_(codes))))
            missing = [car for car in cars if car.inventory_code not in existing]
            session.add_all(missing)
    except SQLAlchemyError as error:
        raise click.ClickException(f"Could not seed {database.path}. Check the database schema.") from error
    click.echo(f"Demo fleet: added {len(missing)}; kept {len(existing)} existing.")
