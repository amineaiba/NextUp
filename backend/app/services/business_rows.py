"""Rows are only found through the business of the logged-in account."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import CounterNotFound, QueueNotFound, ServiceNotFound
from app.models import Counter, Queue, Service


async def get_service(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID
) -> Service:
    stmt = select(Service).where(
        Service.id == service_id, Service.business_id == business_id
    )
    service = await db.scalar(stmt)
    if service is None:
        raise ServiceNotFound
    return service


async def get_counter(
    db: AsyncSession, business_id: uuid.UUID, counter_id: uuid.UUID
) -> Counter:
    stmt = (
        select(Counter)
        .join(Service, Service.id == Counter.service_id)
        .where(Counter.id == counter_id, Service.business_id == business_id)
    )
    counter = await db.scalar(stmt)
    if counter is None:
        raise CounterNotFound
    return counter


async def get_queue(
    db: AsyncSession, business_id: uuid.UUID, queue_id: uuid.UUID
) -> Queue:
    stmt = (
        select(Queue)
        .join(Service, Service.id == Queue.service_id)
        .where(Queue.id == queue_id, Service.business_id == business_id)
    )
    queue = await db.scalar(stmt)
    if queue is None:
        raise QueueNotFound
    return queue
