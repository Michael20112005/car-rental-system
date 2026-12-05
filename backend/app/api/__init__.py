from flask import Blueprint
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException

from ..application.errors import ApplicationError
from .auth import auth_api
from .cars import cars_api
from .customers import customers_api
from .errors import application_error, database_error, http_error, unexpected_error
from .rentals import rentals_api
from .reports import reports_api
from .security import protect_writes

api = Blueprint("api", __name__, url_prefix="/api/v1")
api.register_blueprint(auth_api)
api.register_blueprint(cars_api)
api.register_blueprint(customers_api)
api.register_blueprint(rentals_api)
api.register_blueprint(reports_api)
api.before_request(protect_writes)
api.register_error_handler(ApplicationError, application_error)
api.register_error_handler(OperationalError, database_error)
api.register_error_handler(HTTPException, http_error)
api.register_error_handler(Exception, unexpected_error)


@api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
