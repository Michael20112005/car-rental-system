import sqlite3
from logging import getLogger

from flask import current_app, jsonify, request
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException

from ..application.errors import ApplicationError


STATUS = {
    "validation_error": 422,
    "report_amount_range": 422,
    "invalid_credentials": 401,
    "authentication_required": 401,
    "forbidden": 403,
    "csrf_failed": 403,
    "not_found": 404,
    "email_conflict": 409,
    "inventory_code_conflict": 409,
    "car_state_conflict": 409,
    "car_unavailable": 409,
    "customer_inactive": 409,
    "period_conflict": 409,
    "pickup_missed": 409,
    "pickup_not_today": 409,
    "quote_changed": 409,
    "invalid_transition": 409,
    "idempotency_conflict": 409,
    "payment_confirmation_required": 409,
    "financial_conflict": 409,
    "amount_limit": 409,
    "configuration_unavailable": 503,
    "database_unavailable": 503,
}
HTTP_ERRORS = {
    400: ("invalid_json", "Не вдалося прочитати JSON-запит."),
    404: ("not_found", "Ресурс не знайдено."),
    405: ("method_not_allowed", "Метод не підтримується для цього ресурсу."),
    413: ("payload_too_large", "Перевищено припустимий розмір запиту."),
    415: ("unsupported_media_type", "Надішліть дані як application/json."),
}


def suppress_development_request_logs() -> None:
    getLogger("werkzeug").addFilter(omit_request_details)


def omit_request_details(record) -> bool:
    # Werkzeug's development request lines can include contact searches in the URL.
    return " - - [" not in str(record.msg)


def error_response(code: str, message: str, status: int, fields=None):
    error = {"code": code, "message": message}
    if fields is not None:
        error["fields"] = fields
    response = jsonify(error=error)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return response


def application_error(error: ApplicationError):
    return error_response(error.code, str(error), STATUS[error.code], error.fields)


def http_error(error: HTTPException):
    if not request.path.startswith("/api/"):
        return error
    code, message = HTTP_ERRORS.get(error.code, ("http_error", "HTTP-запит відхилено."))
    response = error_response(code, message, error.code)
    for key, value in error.get_headers():
        if key.lower() not in {"content-type", "content-length"}:
            response.headers.add(key, value)
    return response


def database_error(error: OperationalError):
    original = error.orig
    sqlite_code = getattr(original, "sqlite_errorcode", 0) & 0xFF
    if sqlite_code in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}:
        response = error_response("database_busy", "База даних зайнята. Повторіть запит.", 503)
        response.headers["Retry-After"] = "1"
        return response
    if sqlite_code in {sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_IOERR, sqlite3.SQLITE_READONLY,
                       sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_FULL} or (
        sqlite_code == sqlite3.SQLITE_ERROR and str(original).startswith(("no such table:", "no such column:"))
    ):
        return error_response("database_unavailable", "База даних недоступна.", 503)
    return unexpected_error(error)


def unexpected_error(error: Exception):
    current_app.logger.error("Unexpected API failure (%s)", type(error).__name__)
    return error_response("internal_error", "Сталася внутрішня помилка.", 500)
