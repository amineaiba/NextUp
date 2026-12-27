class AppError(Exception):
    """Base for every error this app raises on purpose."""

    status_code = 500
    detail = "Internal error"
    headers: dict[str, str] | None = None

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class QueueNotOpen(AppError):
    status_code = 404
    detail = "Queue not found or not open"


class QueueNotFound(AppError):
    status_code = 404
    detail = "Queue not found"


class QueueAlreadyLive(AppError):
    status_code = 409
    detail = "This service already has a queue"


class WrongQueueState(AppError):
    status_code = 409
    detail = "The queue is not in a state that allows this"


class NoLiveQueue(AppError):
    status_code = 409
    detail = "This service has no queue right now"


class CounterNotFound(AppError):
    status_code = 404
    detail = "Counter not found"


class CounterHeld(AppError):
    status_code = 409
    detail = "Someone else holds this counter"


class CounterTurnedOff(AppError):
    status_code = 409
    detail = "This counter is turned off"


class NothingToLeave(AppError):
    status_code = 409
    detail = "You do not hold this counter"


class CounterNotHeld(AppError):
    status_code = 403
    detail = "You do not hold this counter"


class BusinessNotFound(AppError):
    status_code = 404
    detail = "Business not found"


class NotAtCounter(AppError):
    status_code = 409
    detail = "This client is not at your counter"


class CannotCall(AppError):
    status_code = 409
    detail = "This client cannot be called"


class AlreadyHasNewPlace(AppError):
    status_code = 409
    detail = "This client already has a new place in the queue"


class EntryNotFound(AppError):
    status_code = 404
    detail = "Entry not found"


class EntryNotActive(AppError):
    status_code = 409
    detail = "You are not in this queue any more"


class CannotRemove(AppError):
    status_code = 409
    detail = "This client cannot be removed"


class EmailTaken(AppError):
    status_code = 409
    detail = "This email already has an account"


class NotLoggedIn(AppError):
    status_code = 401
    detail = "Not logged in"


class OwnerOnly(AppError):
    status_code = 403
    detail = "Only the owner can do this"


class BadCredentials(AppError):
    status_code = 401
    detail = "Wrong email or password"


class InviteNotFound(AppError):
    status_code = 404
    detail = "Invite not found"


class StaffNotFound(AppError):
    status_code = 404
    detail = "Staff member not found"


class OwnerNotRemovable(AppError):
    status_code = 409
    detail = "An owner cannot be removed"


class ServiceNotFound(AppError):
    status_code = 404
    detail = "Service not found"


class TooManyRequests(AppError):
    status_code = 429
    detail = "Too many tries, wait and try again"

    def __init__(self, retry_after: int) -> None:
        super().__init__()
        self.headers = {"Retry-After": str(retry_after)}
