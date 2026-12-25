"""What a client sees after scanning a business's QR code."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import Row, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessNotFound
from app.models import Business, Queue, QueueEntry, Service
from app.models.enums import EntryStatus, QueueStatus
from app.services import queue_session_service


@dataclass(frozen=True)
class Page:
    name: str
    services: Sequence[Row]


async def get_page(db: AsyncSession, business_id: uuid.UUID) -> Page:
    business = await db.get(Business, business_id)
    if business is None:
        raise BusinessNotFound

    stmt = (
        select(
            Service.id,
            Service.name,
            Queue.id.label("queue_id"),
            func.count(QueueEntry.id).label("waiting"),
        )
        .join(
            Queue,
            and_(
                Queue.service_id == Service.id,
                Queue.status == QueueStatus.OPEN,
                queue_session_service.WITHIN_LIFETIME,
            ),
        )
        .outerjoin(
            QueueEntry,
            and_(
                QueueEntry.queue_id == Queue.id,
                QueueEntry.status == EntryStatus.WAITING,
            ),
        )
        .where(Service.business_id == business_id)
        .group_by(Service.id, Queue.id)
        .order_by(Service.name)
    )
    return Page(business.name, (await db.execute(stmt)).all())
