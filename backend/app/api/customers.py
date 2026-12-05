from flask import Blueprint, session

from ..application import access, customers
from ..domain.contacts import normalize_phone
from .security import admin_write, api_database, require_session_configuration, session_user
from .validation import PAGINATION, json_boolean, payload, query, query_boolean, text_field


customers_api = Blueprint("customers", __name__, url_prefix="/customers")
CUSTOMER_FIELDS = {"fullName": text_field(160), "address": text_field(300), "phone": normalize_phone,
                   "isActive": json_boolean}
CUSTOMER_QUERY = PAGINATION | {"q": text_field(160), "active": query_boolean}


@customers_api.before_request
def require_credentials():
    require_session_configuration()
    if "user_id" not in session:
        access.require_active(None)


def customer_json(customer):
    return {"id": customer.id, "email": customer.user.email, "fullName": customer.full_name,
            "address": customer.address, "phone": customer.phone, "isActive": customer.user.is_active}


@customers_api.get("")
def get_customers():
    with api_database().transaction() as db:
        actor = session_user(db)
        access.require_admin(actor)
        items, page, size, total = customers.list_customers(db, actor, query(CUSTOMER_QUERY))
        return {"items": [customer_json(item) for item in items], "page": page, "pageSize": size, "total": total}


@customers_api.get("/<int:customer_id>")
def get_customer(customer_id):
    with api_database().transaction() as db:
        return customer_json(customers.customer_details(db, session_user(db), customer_id))


@customers_api.patch("/<int:customer_id>")
@admin_write
def update_customer(customer_id):
    with api_database().transaction(immediate=True) as db:
        actor = session_user(db)
        access.require_admin(actor)
        return customer_json(customers.update_customer(db, actor, customer_id, payload(CUSTOMER_FIELDS, partial=True)))
