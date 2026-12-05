from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, contains_eager

from ..domain.contacts import compact_phone
from ..domain.models import Customer, User, UserRole
from .access import MAX_SQLITE_ID, require_admin
from .errors import ApplicationError


def list_customers(session: Session, actor: User | None, filters: dict):
    require_admin(actor)
    predicates = [User.role == UserRole.CUSTOMER]
    if "active" in filters:
        predicates.append(User.is_active == filters["active"])
    if "q" in filters:
        term = filters["q"].casefold()
        phone = compact_phone(term).removeprefix("+")
        matches = [func.casefold(Customer.full_name).contains(term, autoescape=True),
                   User.email.contains(term, autoescape=True)]
        if phone.isascii() and phone.isdigit():
            matches.append(Customer.phone.contains(phone, autoescape=True))
        predicates.append(or_(*matches))
    page, page_size = filters.get("page", 1), filters.get("pageSize", 20)
    total = session.scalar(select(func.count()).select_from(Customer).join(Customer.user).where(*predicates))
    items = session.scalars(select(Customer).join(Customer.user).options(contains_eager(Customer.user))
                           .where(*predicates).order_by(Customer.id).offset((page - 1) * page_size)
                           .limit(page_size)).all()
    return items, page, page_size, total


def customer_details(session: Session, actor: User | None, customer_id: int) -> Customer:
    require_admin(actor)
    statement = select(Customer).join(Customer.user).options(contains_eager(Customer.user)).where(
        Customer.id == customer_id, User.role == UserRole.CUSTOMER)
    customer = session.scalar(statement) if 0 < customer_id <= MAX_SQLITE_ID else None
    if customer is None:
        raise ApplicationError("not_found", "Клієнта не знайдено.")
    return customer


def update_customer(session: Session, actor: User | None, customer_id: int, values: dict) -> Customer:
    customer = customer_details(session, actor, customer_id)
    for param, field in (("fullName", "full_name"), ("address", "address"), ("phone", "phone")):
        if param in values:
            setattr(customer, field, values[param])
    if "isActive" in values:
        customer.user.is_active = values["isActive"]
    session.flush()
    return customer
