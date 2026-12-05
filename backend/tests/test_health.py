from flask import Flask

from backend.app import create_app


def test_factory_creates_independent_apps(monkeypatch):
    monkeypatch.delenv("CAR_RENTAL_SECRET_KEY", raising=False)
    first = create_app()

    assert isinstance(first, Flask)
    assert first.secret_key is None
    assert first is not create_app()


def test_health_returns_http_200():
    response = create_app().test_client().get("/api/v1/health")

    assert response.status_code == 200


def test_health_returns_json_contract():
    response = create_app().test_client().get("/api/v1/health")

    assert response.is_json
    assert response.get_json() == {"status": "ok"}
