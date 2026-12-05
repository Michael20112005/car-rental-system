from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from secrets import token_urlsafe

from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from ..domain.models import Customer, User, UserRole
from ..persistence.transactions import Database
from .errors import ApplicationError


@dataclass(frozen=True)
class Account:
    id: int
    email: str
    role: UserRole


def register_customer(database: Database, *, email: str, password: str, full_name: str,
                      address: str, phone: str) -> Account:
    password_hash = generate_password_hash(password, method="scrypt")
    with database.transaction(immediate=True) as session:
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            raise ApplicationError("email_conflict", "Цю адресу вже зареєстровано.")
        user = User(email=email, password_hash=password_hash, role=UserRole.CUSTOMER,
                    created_at=datetime.now(UTC).replace(microsecond=0))
        session.add(user)
        session.flush()
        session.add(Customer(user_id=user.id, full_name=full_name, address=address, phone=phone))
        return Account(user.id, user.email, user.role)


def authenticate(database: Database, email: str, password: str) -> Account:
    with database.transaction() as session:
        row = session.execute(select(User.id, User.email, User.role, User.is_active, User.password_hash)
                              .where(User.email == email)).one_or_none()
    password_hash = row.password_hash if row else unused_password_hash()
    if not check_password_hash(password_hash, password) or row is None or not row.is_active:
        raise ApplicationError("invalid_credentials", "Не вдалося увійти з цими обліковими даними.")
    return Account(row.id, row.email, row.role)


@cache
def unused_password_hash() -> str:
    return generate_password_hash(token_urlsafe(32), method="scrypt")
