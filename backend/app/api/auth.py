from flask import Blueprint, session

from ..application import auth
from ..domain.contacts import normalize_phone
from ..domain.credentials import normalize_email, validate_new_password
from .security import api_database, guest_write, require_session_configuration, session_token, session_user, sign_in
from .validation import payload, text_field


auth_api = Blueprint("auth", __name__, url_prefix="/auth")


def account_json(user):
    return {"id": user.id, "email": user.email, "role": user.role} if user is not None else None


def login_password(value: object) -> str:
    if not isinstance(value, str) or len(value) > 256:
        raise ValueError("Очікується пароль довжиною до 256 символів.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Очікується коректний текст пароля.") from None
    return value


@auth_api.get("/session")
def get_session():
    require_session_configuration()
    user = None
    if "user_id" in session:
        with api_database().transaction() as db_session:
            user = account_json(session_user(db_session))
    return {"user": user, "csrfToken": session_token()}


@auth_api.post("/register")
@guest_write
def register():
    fields = payload({"email": normalize_email, "password": validate_new_password, "fullName": text_field(160),
                      "address": text_field(300), "phone": normalize_phone})
    account = auth.register_customer(api_database(), email=fields["email"], password=fields["password"],
                                     full_name=fields["fullName"], address=fields["address"], phone=fields["phone"])
    return {"user": account_json(account), "csrfToken": sign_in(account.id)}, 201


@auth_api.post("/login")
@guest_write
def login():
    fields = payload({"email": normalize_email, "password": login_password})
    account = auth.authenticate(api_database(), **fields)
    return {"user": account_json(account), "csrfToken": sign_in(account.id)}


@auth_api.post("/logout")
def logout():
    session.clear()
    return "", 204
