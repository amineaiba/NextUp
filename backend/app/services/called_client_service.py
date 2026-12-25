"""A called client who is not served now. Lock order: counter, queue, entry."""

import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotAtCounter
from app.models import Account, Queue, QueueEntry
from app.models.enums import EntryStatus, QueueEventType
from app.services import calling_service, counter_service, event_service


async def mark_no_show(
    db: AsyncSession, account: Account, counter_id: uuid.UUID, entry_id: uuid.UUID
) -> QueueEntry:
    """The first time the client goes to the last place, the second time out."""
    entry = await _require_called_here(db, account, counter_id, entry_id)
    if entry.no_show_count == 0:
        entry.place = await _take_last_place(db, entry.queue_id)
        entry.status = EntryStatus.WAITING
    else:
        entry.status = EntryStatus.NO_SHOW
    entry.no_show_count += 1
    await _leave_counter(db, account, entry, QueueEventType.NO_SHOW)
    return entry


async def put_back(
    db: AsyncSession, account: Account, counter_id: uuid.UUID, entry_id: uuid.UUID
) -> QueueEntry:
    """Undo a wrong call: the old place, and no no-show counted."""
    entry = await _require_called_here(db, account, counter_id, entry_id)
    # Two no-shows mean they were out before this call, so they go back out.
    was_out = entry.no_show_count >= 2
    entry.status = EntryStatus.NO_SHOW if was_out else EntryStatus.WAITING
    await _leave_counter(db, account, entry, QueueEventType.PUT_BACK)
    return entry


async def _require_called_here(
    db: AsyncSession, account: Account, counter_id: uuid.UUID, entry_id: uuid.UUID
) -> QueueEntry:
    await counter_service.require_held(db, account, counter_id)
    entry = await calling_service.find_current(db, counter_id)
    if entry is None or entry.id != entry_id:
        raise NotAtCounter
    return entry


async def _take_last_place(db: AsyncSession, queue_id: uuid.UUID) -> int:
    # One statement, like a join: two clients can never get the same place.
    return await db.scalar(
        update(Queue)
        .where(Queue.id == queue_id)
        .values(last_place=Queue.last_place + 1)
        .returning(Queue.last_place)
        .execution_options(synchronize_session=False)
    )


async def _leave_counter(
    db: AsyncSession,
    account: Account,
    entry: QueueEntry,
    event_type: QueueEventType,
) -> None:
    event_service.add_event(
        db, event_type, entry.queue_id, entry.id, entry.counter_id, account.id
    )
    entry.counter_id = None
    entry.called_at = None
    await db.commit()
