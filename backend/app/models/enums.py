from enum import StrEnum

from sqlalchemy import Enum as SAEnum


class AccountRole(StrEnum):
    OWNER = "owner"
    STAFF = "staff"


class QueueStatus(StrEnum):
    OPEN = "open"
    STOPPED = "stopped"
    ENDED = "ended"


class EntryStatus(StrEnum):
    WAITING = "waiting"
    CALLED = "called"
    DONE = "done"
    NO_SHOW = "no_show"
    LEFT = "left"
    REMOVED = "removed"


# Still in the queue. One phone has one of these per queue.
ACTIVE_STATUSES = (EntryStatus.WAITING, EntryStatus.CALLED)


class QueueEventType(StrEnum):
    QUEUE_OPENED = "queue_opened"
    QUEUE_STOPPED = "queue_stopped"
    QUEUE_REOPENED = "queue_reopened"
    QUEUE_ENDED = "queue_ended"
    JOINED = "joined"
    ADDED = "added"
    CALLED = "called"
    CALLED_OUT_OF_ORDER = "called_out_of_order"
    DONE = "done"
    NO_SHOW = "no_show"
    PUT_BACK = "put_back"
    LEFT = "left"
    REMOVED = "removed"


def db_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    # VARCHAR + CHECK, not a native PG type: adding a value later is a normal
    # migration. values_callable stores "waiting", not "WAITING".
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda e: [member.value for member in e],
    )
