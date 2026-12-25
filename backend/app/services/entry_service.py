import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import and_, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import EntryNotActive, EntryNotFound, QueueNotOpen
from app.models import Counter, Queue, QueueEntry, Service
from app.models.enums import EntryStatus, QueueEventType, QueueStatus
from app.services import event_service, queue_session_service, rate_limit_service

ACTIVE = (EntryStatus.WAITING, EntryStatus.CALLED)
JOINS_PER_ADDRESS = 20
JOIN_WINDOW = timedelta(minutes=1)


@dataclass(frozen=True)
class EntryPlace:
    id: uuid.UUID
    ticket_number: int
    status: EntryStatus
    queue_status: QueueStatus
    people_ahead: int
    service_name: str
    counter_label: str | None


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
        raise QueueNotOpen

    entry = QueueEntry(
        queue_id=queue_id,
        name=name,
        phone_hash=phone_hash,
        ticket_number=given.last_ticket,
        place=given.last_place,
        status=EntryStatus.WAITING,
    )
    db.add(entry)
    # Flush only the entry here, so a failing event insert is never reported
    # as a duplicate join.
    try:
        await db.flush()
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


async def _find_active(
    db: AsyncSession, queue_id: uuid.UUID, phone_hash: str
) -> QueueEntry | None:
    return await db.scalar(
        select(QueueEntry).where(
            QueueEntry.queue_id == queue_id,
            QueueEntry.phone_hash == phone_hash,
            QueueEntry.status.in_(ACTIVE),
        )
    )


async def leave_queue(db: AsyncSession, entry_id: uuid.UUID) -> QueueEntry:
    while True:
        seen = await db.get(QueueEntry, entry_id, populate_existing=True)
        if seen is None:
            raise EntryNotFound
        if seen.status not in ACTIVE:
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


async def get_place(db: AsyncSession, entry_id: uuid.UUID) -> EntryPlace:
    stmt = (
        select(QueueEntry, Service.name, Counter.label)
        .join(Queue, Queue.id == QueueEntry.queue_id)
        .join(Service, Service.id == Queue.service_id)
        # The counter only matters while the client is called to it.
        .outerjoin(
            Counter,
            and_(
                Counter.id == QueueEntry.counter_id,
                QueueEntry.status == EntryStatus.CALLED,
            ),
        )
        .where(QueueEntry.id == entry_id)
        # A poll must show the row as it is now, never what the session remembers.
        .execution_options(populate_existing=True)
    )
    found = (await db.execute(stmt)).one_or_none()
    if found is None:
        raise EntryNotFound
    entry, service_name, counter_label = found

    # Only someone still waiting has people ahead.
    people_ahead = 0
    if entry.status == EntryStatus.WAITING:
        # Two reads, no lock: showing a place may lag a moment (the L8 rule).
        count_stmt = (
            select(func.count())
            .select_from(QueueEntry)
            .where(
                QueueEntry.queue_id == entry.queue_id,
                QueueEntry.status == EntryStatus.WAITING,
                QueueEntry.place < entry.place,
            )
        )
        people_ahead = (await db.execute(count_stmt)).scalar_one()

    return EntryPlace(
        id=entry.id,
        ticket_number=entry.ticket_number,
        status=entry.status,
        queue_status=await queue_session_service.read_status(db, entry.queue_id),
        people_ahead=people_ahead,
        service_name=service_name,
        counter_label=counter_label,
    )
