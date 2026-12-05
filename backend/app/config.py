from os import getenv
from pathlib import Path


def load_config(instance_path: str) -> dict[str, str | Path | None]:
    return {
        "SECRET_KEY": getenv("CAR_RENTAL_SECRET_KEY") or None,
        "DATABASE_PATH": getenv("CAR_RENTAL_DATABASE_PATH") or Path(instance_path) / "car-rental.sqlite3",
    }
