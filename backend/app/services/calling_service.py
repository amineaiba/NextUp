"""Calling clients to a counter. Lock order: counter, then queue, then entry."""

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NoLiveQueue
from app.models import Account, QueueEntry
from app.models.enums import EntryStatus, QueueEventType
from app.services import counter_service, event_service, queue_session_service


async def call_next(
    db: AsyncSession,
    account: Account,
    counter_id: uuid.UUID,
    finishes: uuid.UUID | None,
) -> QueueEntry | None:
    """Return the entry now at the counter."""
    counter = await counter_service.require_held(db, account, counter_id)
    current = await _find_current(db, counter_id)
    if finishes != (current.id if current else None):
        return current

    queue_id = await queue_session_service.lock_live_queue(db, counter.service_id)
    if current is None and queue_id is None:
        raise NoLiveQueue
    if current is not None:
        await _finish(db, account, current)
    called = None
    if queue_id is not None:
        called = await _call_first_waiting(db, account, counter_id, queue_id)
    await db.commit()
    return called


async def _find_current(db: AsyncSession, counter_id: uuid.UUID) -> QueueEntry | None:
    # Whatever its queue: a client can still be here after the queue ended.
    return await db.scalar(
        select(QueueEntry).where(
            QueueEntry.counter_id == counter_id,
            QueueEntry.status == EntryStatus.CALLED,
        )
    )


async def _finish(db: AsyncSession, account: Account, entry: QueueEntry) -> None:
    entry.status = EntryStatus.DONE
    entry.done_at = func.now()
    event_service.add_event(
        db, QueueEventType.DONE, entry.queue_id, entry.id, entry.counter_id, account.id
    )
    # Before the next call: a counter has one called entry, and done is logged first.
    await db.flush()


async def _call_first_waiting(
    db: AsyncSession, account: Account, counter_id: uuid.UUID, queue_id: uuid.UUID
) -> QueueEntry | None:
    # Skip rows another counter is calling right now, so two counters can never
    # get the same client.
    first_waiting = (
        select(QueueEntry.id)
        .where(
            QueueEntry.queue_id == queue_id, QueueEntry.status == EntryStatus.WAITING
        )
        .order_by(QueueEntry.place)
        .limit(1)
        .with_for_update(skip_locked=True)
        .scalar_subquery()
    )
    entry = await db.scalar(
        update(QueueEntry)
        .where(QueueEntry.id == first_waiting)
        .values(status=EntryStatus.CALLED, counter_id=counter_id, called_at=func.now())
        .returning(QueueEntry)
        .execution_options(synchronize_session=False)
    )
    if entry is not None:
        event_service.add_event(
            db, QueueEventType.CALLED, queue_id, entry.id, counter_id, account.id
        )
    return entry
