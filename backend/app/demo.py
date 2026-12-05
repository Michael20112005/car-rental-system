from datetime import datetime

from .domain.models import Car, CarStatus


def demo_cars(created_at: datetime) -> list[Car]:
    rows = [
        ("DEMO-P03-01", "Toyota", "Corolla", "SEDAN", 2022, 82_000_000, 145_000, CarStatus.READY),
        ("DEMO-P03-02", "Volkswagen", "Golf", "HATCHBACK", 2019, 64_000_000, 120_000, CarStatus.READY),
        ("DEMO-P03-03", "Skoda", "Octavia", "WAGON", 2021, 76_000_000, 135_000, CarStatus.READY),
        ("DEMO-P03-04", "Hyundai", "Tucson", "SUV", 2024, 117_000_000, 190_000, CarStatus.READY),
        ("DEMO-P03-05", "Renault", "Trafic", "VAN", 2020, 95_000_000, 165_000, CarStatus.MAINTENANCE),
        ("DEMO-P03-06", "Fiat", "500", "CITY_CAR", 2017, 38_000_000, 92_000, CarStatus.ARCHIVED),
    ]
    return [
        Car(inventory_code=code, brand=brand, model=model, car_type=kind, model_year=year,
            acquisition_cost_minor=price, base_daily_rate_minor=rate, operational_status=status,
            created_at=created_at, archived_at=created_at if status is CarStatus.ARCHIVED else None)
        for code, brand, model, kind, year, price, rate, status in rows
    ]
