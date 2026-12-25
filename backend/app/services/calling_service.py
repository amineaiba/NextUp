"""Calling clients to a counter. Lock order: counter, then queue, then entry."""

import uuid

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AlreadyHasNewPlace,
    CannotCall,
    CounterNotHeld,
    NoLiveQueue,
)
from app.models import Account, QueueEntry
from app.models.enums import EntryStatus, QueueEventType
from app.services import (
    business_rows,
    counter_service,
    event_service,
    queue_session_service,
)


async def call_next(
    db: AsyncSession,
    account: Account,
    counter_id: uuid.UUID,
    finishes: uuid.UUID | None,
) -> QueueEntry | None:
    """Return the entry now at the counter."""
    counter = await counter_service.require_held(db, account, counter_id)
    current = await find_current(db, counter_id)
    if _is_stale(finishes, current):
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


async def call_client(
    db: AsyncSession,
    account: Account,
    counter_id: uuid.UUID,
    entry_id: uuid.UUID,
    finishes: uuid.UUID | None,
) -> QueueEntry | None:
    """Call a chosen client out of order. Return the entry now at the counter."""
    counter = await counter_service.require_held(db, account, counter_id)
    current = await find_current(db, counter_id)
    if _is_stale(finishes, current):
        return current

    queue_id = await queue_session_service.lock_live_queue(db, counter.service_id)
    if queue_id is None:
        raise NoLiveQueue
    if current is not None:
        await _finish(db, account, current)
    # One conditional UPDATE: of two counters calling one client, only one matches.
    try:
        called = await _mark_called(
            db,
            account,
            counter_id,
            QueueEventType.CALLED_OUT_OF_ORDER,
            QueueEntry.id == entry_id,
            QueueEntry.queue_id == queue_id,
            QueueEntry.status.in_([EntryStatus.WAITING, EntryStatus.NO_SHOW]),
        )
    except IntegrityError as exc:
        # The one rule this update can break: one active entry per phone.
        await db.rollback()
        raise AlreadyHasNewPlace from exc
    if called is None:
        # Nothing is committed, so the current client is not finished either.
        raise CannotCall
    await db.commit()
    return called


async def get_current(
    db: AsyncSession, account: Account, counter_id: uuid.UUID
) -> QueueEntry | None:
    counter = await business_rows.get_counter(db, account.business_id, counter_id)
    if counter.held_by_id != account.id:
        raise CounterNotHeld
    return await find_current(db, counter_id)


def _is_stale(finishes: uuid.UUID | None, current: QueueEntry | None) -> bool:
    """The screen that sent this no longer shows who is at the counter."""
    return finishes != (current.id if current else None)


async def find_current(db: AsyncSession, counter_id: uuid.UUID) -> QueueEntry | None:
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
    return await _mark_called(
        db, account, counter_id, QueueEventType.CALLED, QueueEntry.id == first_waiting
    )


async def _mark_called(
    db: AsyncSession,
    account: Account,
    counter_id: uuid.UUID,
    event_type: QueueEventType,
    *which: ColumnElement[bool],
) -> QueueEntry | None:
    entry = await db.scalar(
        update(QueueEntry)
        .where(*which)
        .values(status=EntryStatus.CALLED, counter_id=counter_id, called_at=func.now())
        .returning(QueueEntry)
        .execution_options(synchronize_session=False)
    )
    if entry is not None:
        event_service.add_event(
            db, event_type, entry.queue_id, entry.id, counter_id, account.id
        )
    return entry
