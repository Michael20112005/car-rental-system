import re
from datetime import date

from flask import request

from ..application.errors import ApplicationError


def payload(validators, *, partial: bool = False) -> dict:
    body = request.get_json()
    if not isinstance(body, dict):
        raise ApplicationError("validation_error", "Очікується JSON-об’єкт.", {"body": "Потрібен об’єкт."})
    errors = {name: "Поле недоступне." for name in body.keys() - validators.keys()}
    if partial and not body:
        errors["body"] = "Вкажіть принаймні одне поле."
    if not partial:
        errors.update({name: "Обов’язкове поле." for name in validators.keys() - body.keys()})
    return validate(body, validators, errors)


def query(validators) -> dict:
    errors = {}
    for name, values in request.args.lists():
        if name not in validators:
            errors[name] = "Невідомий параметр."
        elif len(values) != 1:
            errors[name] = "Задайте параметр один раз."
    return validate(request.args, validators, errors)


def validate(values, validators, errors) -> dict:
    parsed = {}
    for name, validator in validators.items():
        if name in values and name not in errors:
            try:
                parsed[name] = validator(values[name])
            except ValueError as error:
                errors[name] = str(error)
    if errors:
        raise ApplicationError("validation_error", "Перевірте вказані поля.", errors)
    return parsed


def text_field(limit: int):
    def parse(value):
        if not isinstance(value, str) or not value.strip() or len(value) > limit or "\0" in value:
            raise ValueError(f"Вкажіть непорожній текст до {limit} символів.")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("Очікується коректний текст.") from None
        return value.strip()
    return parse


def phone_number(value: object) -> str:
    if isinstance(value, str) and len(value) <= 40:
        compact = re.sub(r"[\s().-]", "", value)
        if re.fullmatch(r"\+?[0-9]{5,18}", compact):
            return compact
    raise ValueError("Вкажіть телефон із 5–18 цифр, з міжнародним префіксом або без нього.")


def json_boolean(value: object) -> bool:
    if type(value) is not bool:
        raise ValueError("Очікується true або false.")
    return value


def query_boolean(value: str) -> bool:
    if value not in {"true", "false"}:
        raise ValueError("Очікується true або false.")
    return value == "true"


def integer_field(minimum: int, maximum: int, *, from_query: bool = False):
    def parse(value):
        if from_query and isinstance(value, str) and re.fullmatch(r"[0-9]{1,12}", value):
            value = int(value)
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"Вкажіть ціле число від {minimum} до {maximum}.")
        return value
    return parse


def iso_date(value: str) -> date:
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("Вкажіть коректну дату у форматі YYYY-MM-DD.")


PAGINATION = {"page": integer_field(1, 1_000_000, from_query=True),
              "pageSize": integer_field(1, 100, from_query=True)}
