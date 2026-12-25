import uuid
from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AlreadyInQueue, EntryNotFound, QueueNotOpen
from app.models import Queue, QueueEntry
from app.models.enums import EntryStatus, QueueEventType, QueueStatus
from app.services import event_service, queue_session_service


@dataclass(frozen=True)
class EntryPlace:
    id: uuid.UUID
    ticket_number: int
    status: EntryStatus
    queue_status: QueueStatus
    people_ahead: int


async def join_queue(db: AsyncSession, queue_id: uuid.UUID, email: str) -> QueueEntry:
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
        # The unique constraint compares exact text, so store one form only.
        email=email.lower(),
        ticket_number=given.last_ticket,
        place=given.last_place,
        status=EntryStatus.WAITING,
    )
    db.add(entry)
    # Flush only the entry here, so a failing event insert is never reported
    # as a duplicate join.
    try:
        await db.flush()
    except IntegrityError as exc:
        # Rolling back also undoes the bump above, so a rejected join does not
        # burn a ticket number.
        await db.rollback()
        raise AlreadyInQueue from exc
    event_service.add_event(db, QueueEventType.JOINED, queue_id, entry.id)
    await db.commit()
    return entry


async def get_place(db: AsyncSession, entry_id: uuid.UUID) -> EntryPlace:
    # populate_existing: a poll must show the row as it is now, never what
    # this session already remembers.
    entry = await db.get(QueueEntry, entry_id, populate_existing=True)
    if entry is None:
        raise EntryNotFound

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
    )
