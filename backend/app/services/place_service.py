"""What a client sees of their own entry."""

import uuid
from dataclasses import dataclass

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EntryNotFound
from app.models import Business, Counter, Queue, QueueEntry, Service
from app.models.enums import EntryStatus, QueueStatus
from app.services import queue_session_service


@dataclass(frozen=True)
class EntryPlace:
    id: uuid.UUID
    ticket_number: int
    status: EntryStatus
    queue_status: QueueStatus
    people_ahead: int
    no_show_count: int
    business_id: uuid.UUID
    business_name: str
    service_id: uuid.UUID
    service_name: str
    counter_label: str | None


async def get_place(db: AsyncSession, entry_id: uuid.UUID) -> EntryPlace:
    stmt = (
        select(QueueEntry, Service, Business.name, Counter.label)
        .join(Queue, Queue.id == QueueEntry.queue_id)
        .join(Service, Service.id == Queue.service_id)
        .join(Business, Business.id == Service.business_id)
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
    entry, service, business_name, counter_label = found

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
        no_show_count=entry.no_show_count,
        business_id=service.business_id,
        business_name=business_name,
        service_id=service.id,
        service_name=service.name,
        counter_label=counter_label,
    )
