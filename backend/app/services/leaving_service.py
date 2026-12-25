"""Getting out of a queue. Lock order: counter, then entry."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, CannotRemove, EntryNotActive, EntryNotFound
from app.models import Account, Counter, QueueEntry
from app.models.enums import ACTIVE_STATUSES, EntryStatus, QueueEventType
from app.services import business_rows, event_service

# Staff can also remove someone who is out for no-shows.
REMOVABLE = (*ACTIVE_STATUSES, EntryStatus.NO_SHOW)


async def leave_queue(db: AsyncSession, entry_id: uuid.UUID) -> QueueEntry:
    entry = await _take_out(
        db, entry_id, ACTIVE_STATUSES, EntryStatus.LEFT, EntryNotActive
    )
    event_service.add_event(
        db, QueueEventType.LEFT, entry.queue_id, entry.id, entry.counter_id
    )
    await db.commit()
    return entry


async def remove_entry(
    db: AsyncSession, account: Account, entry_id: uuid.UUID
) -> QueueEntry:
    # Read now: a retry rolls back, and that expires the account.
    account_id = account.id
    await business_rows.get_entry(db, account.business_id, entry_id)
    entry = await _take_out(db, entry_id, REMOVABLE, EntryStatus.REMOVED, CannotRemove)
    event_service.add_event(
        db,
        QueueEventType.REMOVED,
        entry.queue_id,
        entry.id,
        entry.counter_id,
        account_id,
    )
    await db.commit()
    return entry


async def _take_out(
    db: AsyncSession,
    entry_id: uuid.UUID,
    allowed: tuple[EntryStatus, ...],
    status: EntryStatus,
    refusal: type[AppError],
) -> QueueEntry:
    while True:
        seen = await db.get(QueueEntry, entry_id, populate_existing=True)
        if seen is None:
            raise EntryNotFound
        if seen.status not in allowed:
            raise refusal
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
            .values(status=status)
            .returning(QueueEntry)
            .execution_options(synchronize_session=False, populate_existing=True)
        )
        if entry is not None:
            return entry
        # Called or finished in between: start over with no lock held.
        await db.rollback()
