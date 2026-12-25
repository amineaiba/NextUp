import uuid

from sqlalchemy import ColumnElement, and_, case, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    QueueAlreadyLive,
    QueueNotFound,
    WrongQueueState,
)
from app.models import Queue
from app.models.enums import QueueEventType, QueueStatus
from app.services import business_rows, event_service

# Hours, not a day: in a timezone with clock changes, a day can be 23 or 25 hours.
QUEUE_LIFETIME = func.make_interval(0, 0, 0, 0, 24)
# Every read and action uses these, so an expired queue needs no background job.
WITHIN_LIFETIME = Queue.opened_at > func.now() - QUEUE_LIFETIME
IS_LIVE = and_(Queue.status != QueueStatus.ENDED, WITHIN_LIFETIME)


async def find_live_queue(db: AsyncSession, service_id: uuid.UUID) -> Queue | None:
    return await db.scalar(select(Queue).where(Queue.service_id == service_id, IS_LIVE))


async def lock_live_queue(db: AsyncSession, service_id: uuid.UUID) -> uuid.UUID | None:
    """Nobody can end the queue before the commit."""
    live = select(Queue.id).where(Queue.service_id == service_id, IS_LIVE)
    return await db.scalar(live.with_for_update(read=True))


async def read_status(db: AsyncSession, queue_id: uuid.UUID) -> QueueStatus:
    status = case((IS_LIVE, Queue.status), else_=QueueStatus.ENDED)
    return await db.scalar(select(status).where(Queue.id == queue_id))


async def get_live_queue(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID
) -> Queue:
    await business_rows.get_service(db, business_id, service_id)
    queue = await find_live_queue(db, service_id)
    if queue is None:
        raise QueueNotFound
    return queue


async def open_queue(
    db: AsyncSession,
    business_id: uuid.UUID,
    account_id: uuid.UUID,
    service_id: uuid.UUID,
) -> Queue:
    await business_rows.get_service(db, business_id, service_id)
    await _end_expired_queue(db, service_id)
    queue = Queue(service_id=service_id, status=QueueStatus.OPEN)
    db.add(queue)
    # The partial unique index decides, so two opens at once cannot both win.
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise QueueAlreadyLive from exc
    event_service.add_event(
        db, QueueEventType.QUEUE_OPENED, queue.id, account_id=account_id
    )
    await db.commit()
    return queue


async def _end_expired_queue(db: AsyncSession, service_id: uuid.UUID) -> None:
    stmt = (
        update(Queue)
        .where(
            Queue.service_id == service_id,
            Queue.status != QueueStatus.ENDED,
            ~WITHIN_LIFETIME,
        )
        .values(status=QueueStatus.ENDED)
        .returning(Queue.id)
    )
    # No account: the queue ended by its age, not by a person.
    for queue_id in await db.scalars(stmt):
        event_service.add_event(db, QueueEventType.QUEUE_ENDED, queue_id)


async def stop_queue(
    db: AsyncSession,
    business_id: uuid.UUID,
    account_id: uuid.UUID,
    queue_id: uuid.UUID,
) -> Queue:
    return await _change_status(
        db,
        business_id,
        account_id,
        queue_id,
        and_(Queue.status == QueueStatus.OPEN, WITHIN_LIFETIME),
        QueueStatus.STOPPED,
        QueueEventType.QUEUE_STOPPED,
    )


async def reopen_queue(
    db: AsyncSession,
    business_id: uuid.UUID,
    account_id: uuid.UUID,
    queue_id: uuid.UUID,
) -> Queue:
    return await _change_status(
        db,
        business_id,
        account_id,
        queue_id,
        and_(Queue.status == QueueStatus.STOPPED, WITHIN_LIFETIME),
        QueueStatus.OPEN,
        QueueEventType.QUEUE_REOPENED,
    )


async def end_queue(
    db: AsyncSession,
    business_id: uuid.UUID,
    account_id: uuid.UUID,
    queue_id: uuid.UUID,
) -> Queue:
    return await _change_status(
        db,
        business_id,
        account_id,
        queue_id,
        IS_LIVE,
        QueueStatus.ENDED,
        QueueEventType.QUEUE_ENDED,
    )


async def _change_status(
    db: AsyncSession,
    business_id: uuid.UUID,
    account_id: uuid.UUID,
    queue_id: uuid.UUID,
    allowed: ColumnElement[bool],
    status: QueueStatus,
    event_type: QueueEventType,
) -> Queue:
    await business_rows.get_queue(db, business_id, queue_id)
    # One conditional UPDATE: of two people pressing at once, only one matches.
    stmt = (
        update(Queue)
        .where(Queue.id == queue_id, allowed)
        .values(status=status)
        .returning(Queue)
        .execution_options(synchronize_session=False, populate_existing=True)
    )
    queue = await db.scalar(stmt)
    if queue is None:
        raise WrongQueueState
    event_service.add_event(db, event_type, queue_id, account_id=account_id)
    await db.commit()
    return queue
