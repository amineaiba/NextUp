"""Getting into a queue."""

import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import QueueNotOpen, WrongQueueState
from app.models import Account, Queue, QueueEntry
from app.models.enums import (
    ACTIVE_STATUSES,
    EntryStatus,
    QueueEventType,
    QueueStatus,
)
from app.services import (
    business_rows,
    event_service,
    queue_session_service,
    rate_limit_service,
)

JOINS_PER_ADDRESS = 20
JOIN_WINDOW = timedelta(minutes=1)


async def join_queue(
    db: AsyncSession, queue_id: uuid.UUID, name: str, phone_token: str, address: str
) -> tuple[QueueEntry, bool]:
    """Return the phone's active entry, and whether this call created it."""
    phone_hash = security.hash_token(phone_token)
    existing = await _find_active(db, queue_id, phone_hash)
    if existing is not None:
        return existing, False

    hit_id = await rate_limit_service.hit(
        db, "join", address, JOINS_PER_ADDRESS, JOIN_WINDOW
    )
    # Only the entry is flushed here, so a failing event insert is never reported
    # as a duplicate join.
    try:
        entry = await _insert_entry(db, queue_id, name, phone_hash)
        if entry is None:
            raise QueueNotOpen
    except IntegrityError:
        # A second tap got in first. Rolling back also undoes the bump above, so
        # no ticket number is burned.
        await db.rollback()
        existing = await _find_active(db, queue_id, phone_hash)
        if existing is None:
            raise
        await rate_limit_service.forget(db, hit_id)
        await db.commit()
        return existing, False
    event_service.add_event(db, QueueEventType.JOINED, queue_id, entry.id)
    await db.commit()
    return entry, True


async def add_entry(
    db: AsyncSession, account: Account, queue_id: uuid.UUID, name: str
) -> QueueEntry:
    """A client without a phone, added by staff."""
    await business_rows.get_queue(db, account.business_id, queue_id)
    entry = await _insert_entry(db, queue_id, name, None)
    if entry is None:
        raise WrongQueueState
    event_service.add_event(
        db, QueueEventType.ADDED, queue_id, entry.id, account_id=account.id
    )
    await db.commit()
    return entry


async def _insert_entry(
    db: AsyncSession, queue_id: uuid.UUID, name: str, phone_hash: str | None
) -> QueueEntry | None:
    """None when the queue takes no new clients."""
    # One statement, no read-then-write: two clients joining the same second
    # can never be handed the same number or place.
    stmt = (
        update(Queue)
        .where(
            Queue.id == queue_id,
            Queue.status == QueueStatus.OPEN,
            queue_session_service.WITHIN_LIFETIME,
        )
        .values(last_ticket=Queue.last_ticket + 1, last_place=Queue.last_place + 1)
        .returning(Queue.last_ticket, Queue.last_place)
        .execution_options(synchronize_session=False)
    )
    given = (await db.execute(stmt)).one_or_none()
    if given is None:
        return None

    entry = QueueEntry(
        queue_id=queue_id,
        name=name,
        phone_hash=phone_hash,
        ticket_number=given.last_ticket,
        place=given.last_place,
        status=EntryStatus.WAITING,
    )
    db.add(entry)
    await db.flush()
    return entry


async def _find_active(
    db: AsyncSession, queue_id: uuid.UUID, phone_hash: str
) -> QueueEntry | None:
    return await db.scalar(
        select(QueueEntry).where(
            QueueEntry.queue_id == queue_id,
            QueueEntry.phone_hash == phone_hash,
            QueueEntry.status.in_(ACTIVE_STATUSES),
        )
    )
