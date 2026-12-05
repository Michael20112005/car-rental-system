from secrets import token_urlsafe

import pytest

from backend.app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE_PATH": tmp_path / "local.sqlite3"})


@pytest.fixture
def database(app):
    database = app.extensions["database"]
    database.initialize()
    return database


@pytest.fixture
def api_app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE_PATH": tmp_path / "api.sqlite3",
                      "SECRET_KEY": token_urlsafe(32), "SESSION_COOKIE_SECURE": False})
    app.extensions["database"].initialize()
    return app


@pytest.fixture
def demo_password():
    return f" {token_urlsafe(16)} "


@pytest.fixture
def admin_client(api_app, demo_password):
    admin_email = "admin@example.test"
    result = api_app.test_cli_runner().invoke(args=["create-admin", "--email", admin_email],
                                              input=f"{demo_password}\n{demo_password}\n")
    assert result.exit_code == 0, result.output
    client = api_app.test_client()
    guest_token = client.get("/api/v1/auth/session").json["csrfToken"]
    result = client.post("/api/v1/auth/login", json={"email": admin_email, "password": demo_password},
                         headers={"X-CSRF-Token": guest_token})
    assert result.status_code == 200, result.json
    return client, {"X-CSRF-Token": result.json["csrfToken"]}
