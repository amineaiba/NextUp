"""Getting out of a queue. Lock order: counter, then entry."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EntryNotActive, EntryNotFound
from app.models import Counter, QueueEntry
from app.models.enums import ACTIVE_STATUSES, EntryStatus, QueueEventType
from app.services import event_service


async def leave_queue(db: AsyncSession, entry_id: uuid.UUID) -> QueueEntry:
    while True:
        seen = await db.get(QueueEntry, entry_id, populate_existing=True)
        if seen is None:
            raise EntryNotFound
        if seen.status not in ACTIVE_STATUSES:
            raise EntryNotActive
        if seen.status == EntryStatus.CALLED:
            # Next finishes a client without rechecking, so take its lock first.
            await db.execute(
                select(Counter.id)
                .where(Counter.id == seen.counter_id)
                .with_for_update()
            )
        entry = await db.scalar(
            update(QueueEntry)
            .where(
                QueueEntry.id == entry_id,
                QueueEntry.status == seen.status,
                QueueEntry.counter_id.is_not_distinct_from(seen.counter_id),
            )
            .values(status=EntryStatus.LEFT)
            .returning(QueueEntry)
            .execution_options(synchronize_session=False, populate_existing=True)
        )
        if entry is not None:
            break
        # Called or finished in between: start over with no lock held.
        await db.rollback()
    event_service.add_event(
        db, QueueEventType.LEFT, entry.queue_id, entry.id, entry.counter_id
    )
    await db.commit()
    return entry
