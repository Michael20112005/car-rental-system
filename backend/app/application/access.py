from sqlalchemy.orm import Session

from ..domain.models import User, UserRole
from .errors import ApplicationError


MAX_SQLITE_ID = (1 << 63) - 1


def current_user(session: Session, user_id: object) -> User | None:
    if type(user_id) is not int or not 0 < user_id <= MAX_SQLITE_ID:
        return None
    user = session.get(User, user_id)
    return user if user is not None and user.is_active else None


def require_active(user: User | None) -> User:
    if user is None or not user.is_active:
        raise ApplicationError("authentication_required", "Увійдіть, щоб продовжити.")
    return user


def require_admin(user: User | None) -> User:
    user = require_active(user)
    if user.role != UserRole.ADMIN:
        raise ApplicationError("forbidden", "Дія доступна лише адміністратору.")
    return user
