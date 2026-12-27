"""The queue as staff see it."""

import uuid
from collections.abc import Sequence

from sqlalchemy import Row, case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Counter, QueueEntry
from app.models.enums import EntryStatus
from app.services import business_rows

# The order of the groups on screen. Entries in any other state are not shown.
GROUPS = {EntryStatus.CALLED: 0, EntryStatus.WAITING: 1, EntryStatus.NO_SHOW: 2}


async def get_board(
    db: AsyncSession, business_id: uuid.UUID, queue_id: uuid.UUID
) -> Sequence[Row]:
    await business_rows.get_queue(db, business_id, queue_id)
    stmt = (
        select(
            QueueEntry.id,
            QueueEntry.ticket_number,
            QueueEntry.name,
            QueueEntry.status,
            QueueEntry.no_show_count,
            QueueEntry.called_at,
            Counter.label.label("counter_label"),
        )
        .outerjoin(Counter, Counter.id == QueueEntry.counter_id)
        .where(QueueEntry.queue_id == queue_id, QueueEntry.status.in_(GROUPS))
        .order_by(
            case(GROUPS, value=QueueEntry.status),
            QueueEntry.called_at,
            QueueEntry.place,
        )
    )
    return (await db.execute(stmt)).all()
