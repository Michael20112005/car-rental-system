from datetime import timedelta
from os import getenv
from pathlib import Path


def valid_session_secret(value: object) -> bool:
    if isinstance(value, str):
        try:
            value = value.encode("utf-8")
        except UnicodeEncodeError:
            return False
    return isinstance(value, bytes) and len(value) >= 32 and len(set(value)) >= 8


def load_config(instance_path: str) -> dict:
    return {
        "SECRET_KEY": getenv("CAR_RENTAL_SECRET_KEY") or None,
        "DATABASE_PATH": getenv("CAR_RENTAL_DATABASE_PATH") or Path(instance_path) / "car-rental.sqlite3",
        "MAX_CONTENT_LENGTH": 16 * 1024,
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=8),
        "SESSION_REFRESH_EACH_REQUEST": False,
        "SESSION_COOKIE_NAME": "car_rental_session",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": getenv("CAR_RENTAL_COOKIE_SECURE", "true").lower() != "false",
    }
