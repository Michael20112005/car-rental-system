from datetime import datetime

from .models import Rental, RentalAction, RentalStatus, ReturnCondition


class InvalidTransition(ValueError):
    pass


class RentalState:
    actions: tuple[RentalAction, ...] = ()

    def require_action(self, action: RentalAction) -> None:
        if action not in self.actions:
            self.reject_action()

    @staticmethod
    def reject_action() -> None:
        raise InvalidTransition("Ця дія недоступна в поточному стані угоди.")

    def confirm(self, rental: Rental) -> None:
        self.reject_action()

    def cancel(self, rental: Rental) -> None:
        self.reject_action()

    def issue(self, rental: Rental, issued_at: datetime, condition_note: str) -> None:
        self.reject_action()

    def record_return(self, rental: Rental, returned_at: datetime, condition: ReturnCondition,
                      condition_note: str | None) -> None:
        self.reject_action()

    def settle(self, rental: Rental) -> None:
        self.reject_action()


class RequestedState(RentalState):
    actions = (RentalAction.CONFIRM, RentalAction.CANCEL)

    def confirm(self, rental: Rental) -> None:
        rental.status = RentalStatus.CONFIRMED

    def cancel(self, rental: Rental) -> None:
        rental.status = RentalStatus.CANCELLED


class ConfirmedState(RentalState):
    actions = (RentalAction.ISSUE, RentalAction.CANCEL)

    def issue(self, rental: Rental, issued_at: datetime, condition_note: str) -> None:
        if issued_at < rental.created_at:
            raise InvalidTransition("Час видачі передує створенню угоди.")
        if not condition_note.strip():
            raise InvalidTransition("Зазначте стан автомобіля перед видачею.")
        rental.issued_at = issued_at
        rental.issue_condition_note = condition_note
        rental.status = RentalStatus.ACTIVE

    def cancel(self, rental: Rental) -> None:
        rental.status = RentalStatus.CANCELLED


class ActiveState(RentalState):
    actions = (RentalAction.RETURN,)

    def record_return(self, rental: Rental, returned_at: datetime, condition: ReturnCondition,
                      condition_note: str | None) -> None:
        if rental.issued_at is None or returned_at < rental.issued_at:
            raise InvalidTransition("Час повернення передує видачі автомобіля.")
        if condition != ReturnCondition.GOOD and not condition_note:
            raise InvalidTransition("Для пошкодженого авто потрібен опис стану.")
        rental.returned_at = returned_at
        rental.return_condition = condition
        rental.return_condition_note = condition_note
        rental.status = RentalStatus.RETURNED


class ReturnedState(RentalState):
    actions = (RentalAction.SETTLE,)

    def settle(self, rental: Rental) -> None:
        rental.status = RentalStatus.COMPLETED


class ClosedState(RentalState):
    pass


STATES = {
    RentalStatus.REQUESTED: RequestedState(),
    RentalStatus.CONFIRMED: ConfirmedState(),
    RentalStatus.ACTIVE: ActiveState(),
    RentalStatus.RETURNED: ReturnedState(),
    RentalStatus.COMPLETED: ClosedState(),
    RentalStatus.CANCELLED: ClosedState(),
}
