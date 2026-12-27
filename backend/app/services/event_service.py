import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import QueueEvent
from app.models.enums import QueueEventType


def add_event(
    db: AsyncSession,
    event_type: QueueEventType,
    queue_id: uuid.UUID,
    entry_id: uuid.UUID | None = None,
    counter_id: uuid.UUID | None = None,
    account_id: uuid.UUID | None = None,
) -> None:
    # No commit: the event must be saved or dropped together with the change.
    db.add(
        QueueEvent(
            event_type=event_type,
            queue_id=queue_id,
            queue_entry_id=entry_id,
            counter_id=counter_id,
            account_id=account_id,
        )
    )
