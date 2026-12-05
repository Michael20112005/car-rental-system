from flask import Blueprint

api = Blueprint("api", __name__, url_prefix="/api/v1")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
