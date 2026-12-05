from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

import pytest
from sqlalchemy import event, select
from werkzeug.security import check_password_hash

from backend.app import create_app
from backend.app.domain.models import Customer, User, UserRole


AUTH = "/api/v1/auth"


def registration(password, **changes):
    return {"email": "Client@Example.Test ", "password": password, "fullName": "Тест Клієнт",
            "address": "Тестова адреса", "phone": "+380 (00) 000-00-00"} | changes


def csrf(client):
    result = client.get(f"{AUTH}/session")
    assert result.status_code == 200
    assert result.headers["Cache-Control"] == "no-store"
    return {"X-CSRF-Token": result.json["csrfToken"]}


def test_registration_normalizes_persists_and_rotates(api_app, demo_password):
    client = api_app.test_client()
    guest = csrf(client)
    result = client.post(f"{AUTH}/register", json=registration(demo_password), headers=guest)
    assert result.status_code == 201, result.json
    assert result.headers["Cache-Control"] == "no-store"
    assert result.json["csrfToken"] != guest["X-CSRF-Token"]
    assert result.json["user"].keys() == {"id", "email", "role"}
    assert result.json["user"]["role"] == "CUSTOMER"
    assert client.get(f"{AUTH}/session").json == result.json
    with api_app.extensions["database"].transaction() as db:
        user = db.scalars(select(User)).one()
        assert user.email == "client@example.test" and user.role is UserRole.CUSTOMER
        assert user.password_hash.startswith("scrypt:") and check_password_hash(user.password_hash, demo_password)
        assert user.customer.phone == "+380000000000"
        assert user.customer.full_name == "Тест Клієнт" and user.customer.address == "Тестова адреса"


@pytest.mark.parametrize("field", ["fullName", "address", "phone"])
def test_registration_requires_profile_fields(api_app, demo_password, field):
    client = api_app.test_client()
    data = registration(demo_password)
    del data[field]
    result = client.post(f"{AUTH}/register", json=data, headers=csrf(client))
    assert result.status_code == 422 and field in result.json["error"]["fields"]


@pytest.mark.parametrize(("field", "value"), [
    ("email", "bad-address"), ("password", "short"), ("password", "A" * 257), ("password", " " * 12),
    ("role", "ADMIN"), ("isActive", False), ("passwordHash", "fake"), ("id", 1), ("phone", "abc"),
    ("fullName", " " * 5), ("address", "A" * 301),
])
def test_registration_rejects_invalid_and_forbidden_fields(api_app, demo_password, field, value):
    client = api_app.test_client()
    data = registration(demo_password)
    data[field] = value
    result = client.post(f"{AUTH}/register", json=data, headers=csrf(client))
    assert result.status_code == 422 and field in result.json["error"]["fields"]


def test_concurrent_normalized_registration_has_one_winner(api_app, demo_password):
    def register(email):
        client = api_app.test_client()
        return client.post(f"{AUTH}/register", json=registration(demo_password, email=email), headers=csrf(client))

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(register, (" CLIENT@EXAMPLE.TEST ", "client@example.test")))
    assert sorted(response.status_code for response in results) == [201, 409]
    assert next(r for r in results if r.status_code == 409).json["error"]["code"] == "email_conflict"
    with api_app.extensions["database"].transaction() as db:
        assert len(db.scalars(select(User)).all()) == len(db.scalars(select(Customer)).all()) == 1


def test_profile_failure_rolls_back_account_without_exposing_error(api_app, demo_password, caplog):
    database = api_app.extensions["database"]
    with database.engine.begin() as connection:
        connection.exec_driver_sql("CREATE TRIGGER test_profile BEFORE INSERT ON customers "
                                   "BEGIN SELECT RAISE(ABORT, 'test-internal-details'); END")
    client = api_app.test_client()
    result = client.post(f"{AUTH}/register", json=registration(demo_password), headers=csrf(client))
    assert result.status_code == 500 and result.json["error"]["code"] == "internal_error"
    for private in ("test-internal-details", demo_password, "Client@Example.Test"):
        assert private not in caplog.text and private not in result.get_data(as_text=True)
    with database.transaction() as db:
        assert db.scalars(select(User)).all() == db.scalars(select(Customer)).all() == []


def test_csrf_and_auth_headers(api_app, demo_password):
    client = api_app.test_client()
    guest = client.get(f"{AUTH}/session").json
    assert guest["user"] is None and len(guest["csrfToken"]) >= 32
    assert client.post(f"{AUTH}/logout").status_code == 401
    for headers in ({}, {"X-CSRF-Token": "wrong"}, {"X-CSRF-Token": "é"}):
        result = client.post(f"{AUTH}/register", json=registration(demo_password), headers=headers)
        assert result.status_code == 403 and result.json["error"]["code"] == "csrf_failed"


def test_login_preserves_password_and_rotates_then_logout_restarts_session(api_app, demo_password):
    client = api_app.test_client()
    client.post(f"{AUTH}/register", json=registration(demo_password), headers=csrf(client))
    old = csrf(client)
    failures = []
    for email, password in (("client@example.test", demo_password.strip()), ("unknown@example.test", demo_password)):
        result = client.post(f"{AUTH}/login", json={"email": email, "password": password}, headers=old)
        failures.append((result.status_code, result.json))
    assert failures[0] == failures[1] and failures[0][0] == 401
    result = client.post(f"{AUTH}/login", json={"email": "CLIENT@example.test", "password": demo_password}, headers=old)
    assert result.status_code == 200 and result.json["user"]["role"] == "CUSTOMER"
    assert result.json["csrfToken"] != old["X-CSRF-Token"]
    assert client.post(f"{AUTH}/logout", headers=old).status_code == 403
    current_token = result.json["csrfToken"]
    result = client.post(f"{AUTH}/logout", headers={"X-CSRF-Token": current_token})
    assert result.status_code == 204 and not result.data
    guest = client.get(f"{AUTH}/session").json
    assert guest["user"] is None and guest["csrfToken"] != current_token


def test_administrator_logs_in_without_customer_profile(admin_client, api_app):
    client, _ = admin_client
    assert client.get(f"{AUTH}/session").json["user"]["role"] == "ADMIN"
    with api_app.extensions["database"].transaction() as db:
        assert db.scalars(select(Customer)).all() == []


def test_deactivation_clears_cookie_and_rejects_fresh_login(api_app, demo_password):
    client = api_app.test_client()
    client.post(f"{AUTH}/register", json=registration(demo_password), headers=csrf(client))
    old = csrf(client)
    with api_app.extensions["database"].transaction() as db:
        db.scalars(select(User)).one().is_active = False
    assert client.post(f"{AUTH}/logout", headers=old).status_code == 401
    guest = client.get(f"{AUTH}/session").json
    assert guest["user"] is None and guest["csrfToken"] != old["X-CSRF-Token"]
    assert client.post(f"{AUTH}/login", headers=csrf(client), json={"email": "client@example.test",
                                                                   "password": demo_password}).status_code == 401


@pytest.mark.parametrize("secure", [False, True])
def test_cookie_attributes_and_session_expiry(api_app, demo_password, secure):
    api_app.config.update(SESSION_COOKIE_SECURE=secure, PERMANENT_SESSION_LIFETIME=timedelta(seconds=60))
    client = api_app.test_client()
    with patch("itsdangerous.timed.time.time", return_value=1_800_000_000):
        result = client.post(f"{AUTH}/register", json=registration(demo_password), headers=csrf(client))
        cookie = result.headers["Set-Cookie"]
        assert "; HttpOnly" in cookie and "; SameSite=Lax" in cookie and "; Expires=" in cookie
        assert ("; Secure" in cookie) == secure
        assert client.get(f"{AUTH}/session").headers.get("Set-Cookie") is None
    with patch("itsdangerous.timed.time.time", return_value=1_800_000_061):
        assert client.get(f"{AUTH}/session").json["user"] is None


@pytest.mark.parametrize("key", [None, "short", "x" * 80])
def test_invalid_secret_keeps_health_and_cli_working(tmp_path, key):
    app = create_app({"TESTING": True, "DATABASE_PATH": tmp_path / "db.sqlite3", "SECRET_KEY": key})
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    client = app.test_client()
    assert client.get("/api/v1/health").status_code == 200
    for method, url in (("GET", "session"), ("POST", "login"), ("POST", "register"), ("POST", "logout")):
        response = client.open(f"{AUTH}/{url}", method=method)
        assert response.status_code == 503 and response.json["error"]["code"] == "configuration_unavailable"


@pytest.mark.parametrize(("data", "content_type", "status"), [
    ("{", "application/json", 400), ("{}", "text/plain", 415), ("[]", "application/json", 422),
    (" " * 17000, "application/json", 413),
])
def test_json_format_errors(api_app, data, content_type, status):
    client = api_app.test_client()
    response = client.post(f"{AUTH}/register", data=data, content_type=content_type, headers=csrf(client))
    assert response.status_code == status and response.json["error"]["code"]


def test_sqlite_lock_reports_retry_and_missing_database_is_controlled(api_app, demo_password):
    client = api_app.test_client()
    headers = csrf(client)
    database = api_app.extensions["database"]
    event.listen(database.engine, "connect", lambda conn, record: conn.execute("PRAGMA busy_timeout = 1"))
    with database.transaction(immediate=True):
        response = client.post(f"{AUTH}/register", headers=headers, json=registration(demo_password))
        assert response.status_code == 503 and response.headers["Retry-After"] == "1"
        assert response.json["error"]["code"] == "database_busy"
    api_app.extensions["database"].path = database.path.with_name("missing.sqlite3")
    response = client.post(f"{AUTH}/register", headers=headers, json=registration(demo_password))
    assert response.status_code == 503 and response.json["error"]["code"] == "database_unavailable"
