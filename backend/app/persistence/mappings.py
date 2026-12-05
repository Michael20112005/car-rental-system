from sqlalchemy.orm import registry, relationship

from ..domain.models import Car, Customer, FinancialTransaction, Penalty, Rental, RentalEvent, User
from . import schema


mapper_registry = registry(metadata=schema.metadata)

mapper_registry.map_imperatively(User, schema.users, properties={
    "customer": relationship(Customer, back_populates="user", uselist=False, passive_deletes="all"),
    "rental_events": relationship(RentalEvent, back_populates="actor", passive_deletes="all"),
    "financial_transactions": relationship(FinancialTransaction, back_populates="actor", passive_deletes="all"),
})
mapper_registry.map_imperatively(Customer, schema.customers, properties={
    "user": relationship(User, back_populates="customer"),
    "rentals": relationship(Rental, back_populates="customer", passive_deletes="all"),
})
mapper_registry.map_imperatively(Car, schema.cars, properties={
    "rentals": relationship(Rental, back_populates="car", passive_deletes="all"),
})
mapper_registry.map_imperatively(Rental, schema.rentals, properties={
    "customer": relationship(Customer, back_populates="rentals"),
    "car": relationship(Car, back_populates="rentals"),
    "events": relationship(RentalEvent, back_populates="rental", order_by=schema.rental_events.c.id,
                           passive_deletes="all"),
    "penalty": relationship(Penalty, back_populates="rental", uselist=False, passive_deletes="all"),
    "financial_transactions": relationship(FinancialTransaction, back_populates="rental", passive_deletes="all"),
})
mapper_registry.map_imperatively(RentalEvent, schema.rental_events, properties={
    "rental": relationship(Rental, back_populates="events"),
    "actor": relationship(User, back_populates="rental_events"),
})
mapper_registry.map_imperatively(Penalty, schema.penalties, properties={
    "rental": relationship(Rental, back_populates="penalty"),
})
mapper_registry.map_imperatively(FinancialTransaction, schema.financial_transactions, properties={
    "rental": relationship(Rental, back_populates="financial_transactions"),
    "actor": relationship(User, back_populates="financial_transactions"),
})
