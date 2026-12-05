from os import getenv


def load_config() -> dict[str, str | None]:
    return {"SECRET_KEY": getenv("CAR_RENTAL_SECRET_KEY") or None}
