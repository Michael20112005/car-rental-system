from dataclasses import dataclass
from datetime import date
from typing import Protocol

from .models import Car
from .money import round_minor


PRICING_VERSION = "v1"


@dataclass(frozen=True)
class Quote:
    strategy_code: str
    days: int
    daily_rate_minor: int
    planned_rental_minor: int
    deposit_due_minor: int


class PricingStrategy(Protocol):
    def quote(self, car: Car, start_date: date, days: int) -> Quote: ...


def age_adjusted_numerator(car: Car, start_date: date) -> int:
    age = max(0, start_date.year - car.model_year)
    return car.base_daily_rate_minor * (100 - 2 * min(age, 10))


def make_quote(car: Car, strategy_code: str, days: int, daily_rate_minor: int) -> Quote:
    return Quote(strategy_code, days, daily_rate_minor, daily_rate_minor * days,
                 round_minor(car.acquisition_cost_minor * 5, 100))


class StandardPricing:
    def quote(self, car: Car, start_date: date, days: int) -> Quote:
        daily = round_minor(age_adjusted_numerator(car, start_date), 100)
        return make_quote(car, "STANDARD", days, daily)


class LongTermPricing:
    def quote(self, car: Car, start_date: date, days: int) -> Quote:
        daily = round_minor(age_adjusted_numerator(car, start_date) * 90, 10_000)
        return make_quote(car, "LONG_TERM", days, daily)


class PricingService:
    def quote(self, car: Car, start_date: date, end_date: date) -> Quote:
        days = (end_date - start_date).days
        if not 1 <= days <= 90:
            raise ValueError("Rental duration must be between 1 and 90 days")
        strategy: PricingStrategy = LongTermPricing() if days >= 7 else StandardPricing()
        return strategy.quote(car, start_date, days)
