"""Ten people press the same button at once: exactly one wins."""

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import AppError, QueueAlreadyLive, WrongQueueState
from app.models import Account, Queue, QueueEvent, Service
from app.models.enums import AccountRole, QueueEventType, QueueStatus
from app.services import queue_session_service

PEOPLE = 10


async def _staff(session: AsyncSession, queue: Queue) -> Account:
    service = await session.get(Service, queue.service_id)
    account = Account(
        business_id=service.business_id,
        name="Sam",
        email=f"{uuid.uuid4()}@test.dev",
        password_hash="unused",
        role=AccountRole.STAFF,
    )
    session.add(account)
    await session.commit()
    return account


async def _all_at_once(
    press: Callable[[AsyncSession], Awaitable[Queue]],
) -> list[Queue | AppError]:
    async def one() -> Queue | AppError:
        async with async_session() as db:
            try:
                return await press(db)
            except AppError as error:
                return error

    return await asyncio.gather(*(one() for _ in range(PEOPLE)))


async def _count(
    session: AsyncSession, queue: Queue, event_type: QueueEventType
) -> int:
    stmt = (
        select(func.count())
        .select_from(QueueEvent)
        .join(Queue, Queue.id == QueueEvent.queue_id)
        .where(
            Queue.service_id == queue.service_id, QueueEvent.event_type == event_type
        )
    )
    return await session.scalar(stmt)


@pytest.mark.parametrize("old", ["ended", "expired"])
async def test_ten_people_opening_at_once_make_one_queue(
    session: AsyncSession, open_queue: Queue, old: str
):
    account = await _staff(session, open_queue)
    changes = (
        {"status": QueueStatus.ENDED}
        if old == "ended"
        else {"opened_at": func.now() - timedelta(hours=25)}
    )
    await session.execute(
        update(Queue).where(Queue.id == open_queue.id).values(**changes)
    )
    await session.commit()

    results = await _all_at_once(
        lambda db: queue_session_service.open_queue(
            db, account.business_id, account.id, open_queue.service_id
        )
    )

    assert [type(r) for r in results].count(Queue) == 1
    assert [type(r) for r in results].count(QueueAlreadyLive) == PEOPLE - 1
    assert await _count(session, open_queue, QueueEventType.QUEUE_OPENED) == 1
    expired = 1 if old == "expired" else 0
    assert await _count(session, open_queue, QueueEventType.QUEUE_ENDED) == expired


async def test_ten_people_ending_at_once_end_it_once(
    session: AsyncSession, open_queue: Queue
):
    account = await _staff(session, open_queue)

    results = await _all_at_once(
        lambda db: queue_session_service.end_queue(
            db, account.business_id, account.id, open_queue.id
        )
    )

    assert [type(r) for r in results].count(Queue) == 1
    assert [type(r) for r in results].count(WrongQueueState) == PEOPLE - 1
    assert await _count(session, open_queue, QueueEventType.QUEUE_ENDED) == 1
