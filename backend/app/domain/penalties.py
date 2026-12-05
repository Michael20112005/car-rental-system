from .models import ReturnCondition
from .money import round_minor


class PenaltyPolicy:
    version = "v1"

    def assess(self, acquisition_cost_minor: int, condition: ReturnCondition) -> int:
        per_thousand = {ReturnCondition.GOOD: 0, ReturnCondition.MINOR_DAMAGE: 5, ReturnCondition.MAJOR_DAMAGE: 60}
        return round_minor(acquisition_cost_minor * per_thousand[condition], 1_000)
