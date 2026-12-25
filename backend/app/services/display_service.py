"""What the TV in the waiting room shows: called numbers, never names."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import groupby

from sqlalchemy import Row, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessNotFound
from app.models import Business, Counter, Queue, QueueEntry, Service
from app.models.enums import EntryStatus
from app.services import queue_session_service


@dataclass(frozen=True)
class DisplayQueue:
    id: uuid.UUID
    service_name: str
    waiting: int
    called: Sequence[Row]


@dataclass(frozen=True)
class Display:
    name: str
    queues: list[DisplayQueue]


async def get_display(db: AsyncSession, business_id: uuid.UUID) -> Display:
    business = await db.get(Business, business_id)
    if business is None:
        raise BusinessNotFound

    waiting = (
        select(func.count())
        .where(
            QueueEntry.queue_id == Queue.id, QueueEntry.status == EntryStatus.WAITING
        )
        .correlate(Queue)
        .scalar_subquery()
    )
    # One row per called client. A queue without one still gives a row.
    stmt = (
        select(
            Queue.id,
            Service.name.label("service_name"),
            waiting.label("waiting"),
            QueueEntry.ticket_number,
            QueueEntry.called_at,
            Counter.label.label("counter_label"),
        )
        .join(Service, Service.id == Queue.service_id)
        .outerjoin(
            QueueEntry,
            and_(
                QueueEntry.queue_id == Queue.id,
                QueueEntry.status == EntryStatus.CALLED,
            ),
        )
        .outerjoin(Counter, Counter.id == QueueEntry.counter_id)
        .where(Service.business_id == business_id, queue_session_service.IS_LIVE)
        .order_by(Service.name, Queue.id, QueueEntry.called_at.desc())
    )
    queues = []
    for _, group in groupby(await db.execute(stmt), key=lambda row: row.id):
        rows = list(group)
        queues.append(
            DisplayQueue(
                id=rows[0].id,
                service_name=rows[0].service_name,
                waiting=rows[0].waiting,
                called=[row for row in rows if row.ticket_number is not None],
            )
        )
    return Display(business.name, queues)
