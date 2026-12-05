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
