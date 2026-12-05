from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from sqlalchemy.orm import Session

from ..domain.models import Car, TransactionKind
from ..domain.money import round_minor
from ..persistence import report_queries
from .errors import ApplicationError


MAX_SAFE_INTEGER = (1 << 53) - 1
SECOND = timedelta(seconds=1)


@dataclass(frozen=True)
class ReportPeriod:
    start: datetime
    end: datetime
    as_of: datetime

    @property
    def cutoff(self) -> datetime:
        return min(self.end, self.as_of)


class Report(Protocol):
    def build(self, db: Session, period: ReportPeriod, cars: list[Car], car_id: int | None) -> dict: ...


def car_fields(car: Car) -> dict:
    return {"carId": car.id, "inventoryCode": car.inventory_code, "brand": car.brand, "model": car.model}


def union_seconds(intervals: list[tuple[datetime, datetime]]) -> int:
    merged_until = None
    seconds = 0
    for start, end in sorted(intervals):
        if merged_until is not None:
            start = max(start, merged_until)
        if start < end:
            seconds += (end - start) // SECOND
            merged_until = end
    return seconds


def occupancy_metrics(fleet: int, occupied: int) -> dict:
    return {"fleetSeconds": fleet, "occupiedSeconds": occupied,
            "fleetHours": round_minor(fleet * 100, 3600) / 100,
            "occupiedHours": round_minor(occupied * 100, 3600) / 100,
            "occupancyPercent": round_minor(occupied * 10_000, fleet) / 100 if fleet else None}


class OccupancyReport:
    def build(self, db: Session, period: ReportPeriod, cars: list[Car], car_id: int | None) -> dict:
        windows = {car.id: (max(period.start, car.created_at), min(period.cutoff, car.archived_at or period.cutoff))
                   for car in cars}
        intervals = defaultdict(list)
        occupied_now = set()
        for identifier, issued, returned in report_queries.physical_intervals(
            db, period.start, period.cutoff, period.as_of, car_id
        ):
            if issued <= period.as_of and (returned is None or returned > period.as_of):
                occupied_now.add(identifier)
            start, end = windows[identifier]
            left, right = max(start, issued), min(end, returned or end)
            if left < right:
                intervals[identifier].append((left, right))

        items = []
        fleet_total = occupied_total = 0
        for car in cars:
            start, end = windows[car.id]
            fleet = max(0, (end - start) // SECOND)
            occupied = union_seconds(intervals[car.id])
            fleet_total += fleet
            occupied_total += occupied
            items.append(car_fields(car) | {"operationalStatus": car.operational_status,
                                            "currentlyOccupied": car.id in occupied_now} |
                         occupancy_metrics(fleet, occupied))
        return {"items": items, "totals": occupancy_metrics(fleet_total, occupied_total)}


def finance_metrics(entries: Counter[TransactionKind], opening: int) -> dict:
    received = entries[TransactionKind.DEPOSIT_RECEIVED]
    refunded = entries[TransactionKind.DEPOSIT_REFUNDED]
    applied = entries[TransactionKind.DEPOSIT_APPLIED]
    paid = entries[TransactionKind.PENALTY_RECEIVED]
    rental = entries[TransactionKind.RENTAL_RECEIVED]
    result = {"rentalRevenueMinor": rental, "depositReceivedMinor": received, "depositRefundedMinor": refunded,
              "depositAppliedMinor": applied, "penaltyReceivedMinor": paid, "penaltyRevenueMinor": applied + paid,
              "totalRevenueMinor": rental + applied + paid, "openingDepositBalanceMinor": opening,
              "closingDepositBalanceMinor": opening + received - refunded - applied}
    if any(abs(value) > MAX_SAFE_INTEGER for value in result.values()):
        raise ApplicationError("report_amount_range", "Підсумкова грошова сума виходить за межі точної передачі JSON.")
    return result


class FinanceReport:
    def build(self, db: Session, period: ReportPeriod, cars: list[Car], car_id: int | None) -> dict:
        opening = Counter()
        entries = defaultdict(Counter)
        for identifier, kind, amount, posted in report_queries.finance_entries(
            db, period.start, period.end, period.as_of, car_id
        ):
            if posted < period.start:
                opening[identifier] += amount if kind == TransactionKind.DEPOSIT_RECEIVED else -amount
            else:
                entries[identifier][kind] += amount

        items = []
        totals = Counter()
        for car in cars:
            activity = entries[car.id]
            totals.update(activity)
            items.append(car_fields(car) | finance_metrics(activity, opening[car.id]))
        return {"currency": "UAH", "items": items, "totals": finance_metrics(totals, sum(opening.values()))}
