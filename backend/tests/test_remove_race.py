"""A remove at the same moment as a call."""

import asyncio
import uuid
from collections.abc import Awaitable, Callable

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import CannotCall, CannotRemove
from app.models import Account, Queue, QueueEntry
from app.models.enums import EntryStatus
from app.services import (
    calling_service,
    counter_service,
    joining_service,
    leaving_service,
)
from tests.room import add_staff

PEOPLE = 10


async def _room(
    session: AsyncSession, queue: Queue, counter_id: uuid.UUID
) -> tuple[Account, list[uuid.UUID]]:
    (account,) = await add_staff(session, queue, 1)
    async with async_session() as db:
        await counter_service.hold(db, account, counter_id, False)
        entries = [
            (
                await joining_service.join_queue(
                    db, queue.id, "Lina", str(uuid.uuid4()), str(uuid.uuid4())
                )
            )[0].id
            for _ in range(2)
        ]
    return account, entries


def _remover(account_id: uuid.UUID, entry_id: uuid.UUID) -> Callable[[], Awaitable]:
    async def remove() -> None:
        async with async_session() as db:
            # As in a request: the account lives in the session that removes.
            account = await db.get(Account, account_id)
            await leaving_service.remove_entry(db, account, entry_id)

    return remove


async def _states(queue_id: uuid.UUID) -> list[EntryStatus]:
    stmt = (
        select(QueueEntry.status)
        .where(QueueEntry.queue_id == queue_id)
        .order_by(QueueEntry.ticket_number)
    )
    async with async_session() as db:
        return list(await db.scalars(stmt))


async def test_ten_removes_wait_for_a_next_that_is_finishing_the_client(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    account, (first, _) = await _room(session, open_queue, counter_id)
    async with async_session() as db:
        await calling_service.call_next(db, account, counter_id, None)

    async with async_session() as calling:
        # Next has the counter but has not finished the client yet.
        await counter_service.require_held(calling, account, counter_id)
        remove = _remover(account.id, first)
        removing = [asyncio.create_task(remove()) for _ in range(PEOPLE)]
        done, _ = await asyncio.wait(removing, timeout=0.5)
        assert not done
        await calling_service.call_next(calling, account, counter_id, first)

    results = await asyncio.gather(*removing, return_exceptions=True)
    assert [type(result) for result in results] == [CannotRemove] * PEOPLE
    assert await _states(open_queue.id) == [EntryStatus.DONE, EntryStatus.CALLED]


async def test_a_call_of_a_client_being_removed_is_refused(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    account, (first, _) = await _room(session, open_queue, counter_id)

    async def call() -> None:
        async with async_session() as db:
            await calling_service.call_client(db, account, counter_id, first, None)

    async with async_session() as removing:
        # The remove has the entry but has not committed yet.
        await removing.execute(
            select(QueueEntry).where(QueueEntry.id == first).with_for_update()
        )
        calling = asyncio.create_task(call())
        done, _ = await asyncio.wait({calling}, timeout=0.5)
        assert not done
        await leaving_service.remove_entry(removing, account, first)

    (result,) = await asyncio.gather(calling, return_exceptions=True)
    assert type(result) is CannotCall
    assert await _states(open_queue.id) == [EntryStatus.REMOVED, EntryStatus.WAITING]


async def test_ten_removes_and_a_next_leave_one_clear_state(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    account, (first, _) = await _room(session, open_queue, counter_id)

    async def call() -> QueueEntry | None:
        async with async_session() as db:
            return await calling_service.call_next(db, account, counter_id, None)

    remove = _remover(account.id, first)
    called, *results = await asyncio.gather(
        call(), *(remove() for _ in range(PEOPLE)), return_exceptions=True
    )

    # Next before the remove: it called the first, who was then removed.
    # Remove before Next: it called the second. Both are clear, one remove wins.
    assert [type(result) for result in results].count(CannotRemove) == PEOPLE - 1
    states = await _states(open_queue.id)
    assert states[0] == EntryStatus.REMOVED
    expected = EntryStatus.WAITING if called.id == first else EntryStatus.CALLED
    assert states[1] == expected


async def test_ten_removes_that_lose_to_a_call_remove_the_called_client_once(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    account, (first, _) = await _room(session, open_queue, counter_id)

    async with async_session() as calling:
        # A call that has the entry but has not committed yet.
        await calling.execute(
            update(QueueEntry)
            .where(QueueEntry.id == first)
            .values(status=EntryStatus.CALLED, counter_id=counter_id)
        )
        remove = _remover(account.id, first)
        removing = [asyncio.create_task(remove()) for _ in range(PEOPLE)]
        done, _ = await asyncio.wait(removing, timeout=0.5)
        assert not done
        await calling.commit()

    results = await asyncio.gather(*removing, return_exceptions=True)
    assert [type(result) for result in results].count(CannotRemove) == PEOPLE - 1
    assert results.count(None) == 1
    assert await _states(open_queue.id) == [EntryStatus.REMOVED, EntryStatus.WAITING]
