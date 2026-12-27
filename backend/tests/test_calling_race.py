import asyncio
import uuid

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import CannotCall, NoLiveQueue
from app.models import Account, Counter, Queue, QueueEntry
from app.models.enums import EntryStatus, QueueStatus
from app.services import (
    calling_service,
    counter_service,
    joining_service,
    queue_session_service,
)
from tests.room import add_staff

PEOPLE = 10


async def _join(queue_id: uuid.UUID, count: int) -> list[uuid.UUID]:
    async with async_session() as db:
        return [
            (
                await joining_service.join_queue(
                    db, queue_id, "Lina", str(uuid.uuid4()), str(uuid.uuid4())
                )
            )[0].id
            for _ in range(count)
        ]


async def _hold(account: Account, counter_id: uuid.UUID) -> None:
    async with async_session() as db:
        await counter_service.hold(db, account, counter_id, False)


async def _next(
    account: Account, counter_id: uuid.UUID, finishes: uuid.UUID | None = None
) -> QueueEntry | None:
    async with async_session() as db:
        return await calling_service.call_next(db, account, counter_id, finishes)


async def _press_together(
    presses: list[tuple[Account, uuid.UUID, uuid.UUID | None]],
) -> list[QueueEntry | None]:
    # Without this, the first caller commits before the others have connected.
    connected = asyncio.Barrier(len(presses))

    async def press(
        account: Account, counter_id: uuid.UUID, finishes: uuid.UUID | None
    ) -> QueueEntry | None:
        async with async_session() as db:
            await db.connection()
            await connected.wait()
            return await calling_service.call_next(db, account, counter_id, finishes)

    return await asyncio.gather(*(press(*each) for each in presses))


async def _states(queue_id: uuid.UUID) -> list[EntryStatus]:
    stmt = (
        select(QueueEntry.status)
        .where(QueueEntry.queue_id == queue_id)
        .order_by(QueueEntry.ticket_number)
    )
    async with async_session() as db:
        return list(await db.scalars(stmt))


async def test_ten_counters_pressing_next_get_ten_different_clients(
    session: AsyncSession, open_queue: Queue
):
    accounts = await add_staff(session, open_queue, PEOPLE)
    counters = [
        Counter(label="Extra", service_id=open_queue.service_id, held_by_id=account.id)
        for account in accounts
    ]
    session.add_all(counters)
    await session.commit()
    joined = await _join(open_queue.id, PEOPLE)

    called = await _press_together(
        [
            (account, counter.id, None)
            for account, counter in zip(accounts, counters, strict=True)
        ]
    )

    assert {entry.id for entry in called} == set(joined)
    assert await _states(open_queue.id) == [EntryStatus.CALLED] * PEOPLE


async def test_ten_counters_calling_the_same_client_get_it_once(
    session: AsyncSession, open_queue: Queue
):
    accounts = await add_staff(session, open_queue, PEOPLE)
    counters = [
        Counter(label="Extra", service_id=open_queue.service_id, held_by_id=account.id)
        for account in accounts
    ]
    session.add_all(counters)
    await session.commit()
    *_, wanted = await _join(open_queue.id, PEOPLE + 1)
    # Each counter has a client, who must not be finished by a lost call.
    busy = [
        (account, counter.id, (await _next(account, counter.id)).id)
        for account, counter in zip(accounts, counters, strict=True)
    ]
    connected = asyncio.Barrier(PEOPLE)

    async def call(
        account: Account, counter_id: uuid.UUID, current: uuid.UUID
    ) -> QueueEntry:
        async with async_session() as db:
            await db.connection()
            await connected.wait()
            return await calling_service.call_client(
                db, account, counter_id, wanted, current
            )

    results = await asyncio.gather(
        *(call(*each) for each in busy), return_exceptions=True
    )

    refused = [result for result in results if isinstance(result, CannotCall)]
    assert len(refused) == PEOPLE - 1
    states = await _states(open_queue.id)
    assert states.count(EntryStatus.DONE) == 1
    assert states.count(EntryStatus.CALLED) == PEOPLE
    assert states[-1] == EntryStatus.CALLED


async def test_ten_taps_on_one_counter_finish_one_client(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    (account,) = await add_staff(session, open_queue, 1)
    await _hold(account, counter_id)
    first, second, _ = await _join(open_queue.id, 3)
    await _next(account, counter_id)

    results = await _press_together([(account, counter_id, first)] * PEOPLE)

    assert {entry.id for entry in results} == {second}
    assert await _states(open_queue.id) == [
        EntryStatus.DONE,
        EntryStatus.CALLED,
        EntryStatus.WAITING,
    ]


async def test_next_waits_for_an_end_and_then_calls_nobody(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    (account,) = await add_staff(session, open_queue, 1)
    await _hold(account, counter_id)
    await _join(open_queue.id, 1)

    async with async_session() as ending:
        await ending.execute(
            update(Queue)
            .where(Queue.id == open_queue.id)
            .values(status=QueueStatus.ENDED)
        )
        pressed = asyncio.create_task(_next(account, counter_id))
        done, _ = await asyncio.wait({pressed}, timeout=0.5)
        assert not done
        await ending.commit()

    with pytest.raises(NoLiveQueue):
        await pressed
    assert await _states(open_queue.id) == [EntryStatus.WAITING]


async def test_an_end_waits_for_a_next_that_already_started(
    session: AsyncSession, open_queue: Queue
):
    (account,) = await add_staff(session, open_queue, 1)

    async def end() -> Queue:
        async with async_session() as db:
            return await queue_session_service.end_queue(
                db, account.business_id, account.id, open_queue.id
            )

    async with async_session() as calling:
        await queue_session_service.lock_live_queue(calling, open_queue.service_id)
        ending = asyncio.create_task(end())
        done, _ = await asyncio.wait({ending}, timeout=0.5)
        assert not done
        await calling.commit()

    assert (await ending).status == QueueStatus.ENDED


async def test_the_database_refuses_two_called_clients_at_one_counter(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    await _join(open_queue.id, 2)

    with pytest.raises(IntegrityError, match="uq_queue_entries_called_counter"):
        await session.execute(
            update(QueueEntry)
            .where(QueueEntry.queue_id == open_queue.id)
            .values(status=EntryStatus.CALLED, counter_id=counter_id)
        )
    await session.rollback()
