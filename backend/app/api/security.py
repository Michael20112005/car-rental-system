from hmac import compare_digest
from secrets import token_urlsafe

from flask import current_app, request, session
from sqlalchemy.orm import Session

from ..application import access
from ..application.errors import ApplicationError
from ..persistence.transactions import Database


def api_database() -> Database:
    database = current_app.extensions["database"]
    if not database.path.is_file():
        raise ApplicationError("database_unavailable", "База даних недоступна.")
    return database


def require_session_configuration() -> None:
    if not current_app.secret_key:
        raise ApplicationError("configuration_unavailable", "Сеанси користувачів не налаштовано.")


def session_user(db_session: Session):
    if "user_id" not in session:
        return None
    user = access.current_user(db_session, session["user_id"])
    if user is None:
        session.clear()
    return user


def session_token() -> str:
    token = session.get("csrf_token")
    if token is None:
        token = token_urlsafe(32)
        session["csrf_token"] = token
        session.permanent = True
    return token


def sign_in(user_id: int) -> str:
    session.clear()
    session["user_id"] = user_id
    return session_token()


def guest_write(view):
    view.allow_guest_write = True
    return view


def admin_write(view):
    view.admin_write = True
    return view


def protect_writes() -> None:
    if request.method not in {"POST", "PATCH", "PUT", "DELETE"}:
        return
    require_session_configuration()
    view = current_app.view_functions[request.endpoint]
    if not getattr(view, "allow_guest_write", False):
        if "user_id" not in session:
            access.require_active(None)
        with api_database().transaction() as db_session:
            check_role = access.require_admin if getattr(view, "admin_write", False) else access.require_active
            check_role(session_user(db_session))

    expected = session.get("csrf_token")
    received = request.headers.get("X-CSRF-Token")
    if not expected or not received or not compare_digest(expected.encode(), received.encode()):
        raise ApplicationError("csrf_failed", "Токен CSRF відсутній або застарів.")
