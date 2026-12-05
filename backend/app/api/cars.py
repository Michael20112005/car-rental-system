from flask import Blueprint, url_for

from ..application import fleet
from ..domain.models import CarStatus
from ..persistence.schema import MAX_DAILY_RATE_MINOR, MAX_MONEY_MINOR
from .security import admin_write, api_database, session_user
from .validation import PAGINATION, integer_field, iso_date, payload, query, text_field


cars_api = Blueprint("cars", __name__, url_prefix="/cars")


def operational_status(value: object) -> CarStatus:
    try:
        return CarStatus(value)
    except (ValueError, TypeError):
        raise ValueError("Виберіть READY, MAINTENANCE або ARCHIVED.") from None


CAR_FIELDS = {
    "inventoryCode": ("inventory_code", text_field(40)),
    "brand": ("brand", text_field(80)),
    "model": ("model", text_field(80)),
    "carType": ("car_type", text_field(50)),
    "modelYear": ("model_year", integer_field(1900, 9999)),
    "acquisitionCostMinor": ("acquisition_cost_minor", integer_field(100, MAX_MONEY_MINOR)),
    "baseDailyRateMinor": ("base_daily_rate_minor", integer_field(100, MAX_DAILY_RATE_MINOR)),
}
PERIOD_QUERY = {"startDate": iso_date, "endDate": iso_date}
CAR_QUERY = PAGINATION | PERIOD_QUERY | {
    "brand": text_field(80), "carType": text_field(50), "modelYear": integer_field(1900, 9999, from_query=True),
    "operationalStatus": operational_status,
}


def car_payload(*, partial: bool = False) -> dict:
    fields = CAR_FIELDS | {"operationalStatus": ("operational_status", operational_status)} if partial else CAR_FIELDS
    values = payload({name: validator for name, (_, validator) in fields.items()}, partial=partial)
    return {fields[name][0]: value for name, value in values.items()}


def car_json(row, admin: bool):
    car, available, occupied = row
    result = {"id": car.id, "brand": car.brand, "model": car.model, "carType": car.car_type,
              "modelYear": car.model_year, "baseDailyRateMinor": car.base_daily_rate_minor,
              "currency": "UAH", "available": available, "currentlyOccupied": occupied}
    if admin:
        result.update(inventoryCode=car.inventory_code, acquisitionCostMinor=car.acquisition_cost_minor,
                      operationalStatus=car.operational_status,
                      archivedAt=car.archived_at.isoformat().replace("+00:00", "Z") if car.archived_at else None)
    return result


@cars_api.get("")
def get_cars():
    filters = query(CAR_QUERY)
    with api_database().transaction() as db:
        user = session_user(db)
        rows, page, size, total = fleet.list_cars(db, user, filters)
        admin = fleet.can_see_internal_fields(user)
        return {"items": [car_json(row, admin) for row in rows], "page": page, "pageSize": size, "total": total}


@cars_api.get("/<int:car_id>")
def get_car(car_id):
    filters = query(PERIOD_QUERY)
    with api_database().transaction() as db:
        user = session_user(db)
        return car_json(fleet.car_details(db, user, car_id, filters), fleet.can_see_internal_fields(user))


@cars_api.post("")
@admin_write
def create_car():
    values = car_payload()
    with api_database().transaction(immediate=True) as db:
        user = session_user(db)
        car = fleet.create_car(db, user, values)
        result = car_json(fleet.car_details(db, user, car.id, {}), True)
    return result, 201, {"Location": url_for("api.cars.get_car", car_id=result["id"])}


@cars_api.patch("/<int:car_id>")
@admin_write
def update_car(car_id):
    values = car_payload(partial=True)
    with api_database().transaction(immediate=True) as db:
        user = session_user(db)
        car = fleet.update_car(db, user, car_id, values)
        return car_json(fleet.car_details(db, user, car.id, {}), True)
