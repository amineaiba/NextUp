import asyncio
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import CounterHeld, CounterNotHeld, NotLoggedIn
from app.models import Account, Counter, Queue, Service
from app.models.enums import AccountRole
from app.services import counter_service, staff_service

PEOPLE = 10


async def _staff(session: AsyncSession, queue: Queue, count: int) -> list[Account]:
    service = await session.get(Service, queue.service_id)
    accounts = [
        Account(
            business_id=service.business_id,
            name=f"Staff {number}",
            email=f"{uuid.uuid4()}@test.dev",
            password_hash="unused",
            role=AccountRole.STAFF,
        )
        for number in range(count)
    ]
    session.add_all(accounts)
    await session.commit()
    return accounts


async def _second_counter(session: AsyncSession, queue: Queue) -> uuid.UUID:
    counter = Counter(label="Counter B", service_id=queue.service_id)
    session.add(counter)
    await session.commit()
    return counter.id


async def _hold(account: Account, counter_id: uuid.UUID, take_over: bool = False):
    async with async_session() as db:
        return await counter_service.hold(db, account, counter_id, take_over)


async def _holder_of(counter_id: uuid.UUID) -> uuid.UUID | None:
    async with async_session() as db:
        return await db.scalar(
            select(Counter.held_by_id).where(Counter.id == counter_id)
        )


async def test_ten_people_taking_a_free_counter_give_it_to_one(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    accounts = await _staff(session, open_queue, PEOPLE)

    # Without this, the first caller commits before the others have connected.
    connected = asyncio.Barrier(PEOPLE)

    async def press(account: Account):
        async with async_session() as db:
            await db.connection()
            await connected.wait()
            return await counter_service.hold(db, account, counter_id, False)

    results = await asyncio.gather(
        *(press(account) for account in accounts), return_exceptions=True
    )

    types = [type(result) for result in results]
    assert types.count(counter_service.CounterView) == 1
    assert types.count(CounterHeld) == PEOPLE - 1
    winner = accounts[types.index(counter_service.CounterView)]
    assert await _holder_of(counter_id) == winner.id


async def test_two_people_swapping_counters_do_not_deadlock(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    other_id = await _second_counter(session, open_queue)
    first, second = await _staff(session, open_queue, 2)
    await _hold(first, counter_id)
    await _hold(second, other_id)

    # Several rounds: one lucky order would hide a deadlock.
    for _ in range(PEOPLE):
        await asyncio.gather(
            _hold(first, other_id, take_over=True),
            _hold(second, counter_id, take_over=True),
        )
        assert await _holder_of(other_id) == first.id
        assert await _holder_of(counter_id) == second.id
        counter_id, other_id = other_id, counter_id


async def test_a_removed_person_cannot_end_up_holding_a_counter(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    # The request logged in before the owner removed the person.
    (account,) = await _staff(session, open_queue, 1)
    async with async_session() as db:
        await staff_service.remove_staff(db, account.business_id, account.id)

    with pytest.raises(NotLoggedIn):
        await _hold(account, counter_id)

    assert await _holder_of(counter_id) is None


async def test_only_the_holder_may_act_at_a_counter(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    holder, colleague = await _staff(session, open_queue, 2)
    await _hold(holder, counter_id)

    async with async_session() as db:
        with pytest.raises(CounterNotHeld):
            await counter_service.require_held(db, colleague, counter_id)

    async with async_session() as db:
        await counter_service.require_held(db, holder, counter_id)
        take_over = asyncio.create_task(_hold(colleague, counter_id, take_over=True))
        done, _ = await asyncio.wait({take_over}, timeout=0.5)
        # Waits for the action to commit.
        assert not done
        await db.commit()
    await take_over
    assert await _holder_of(counter_id) == colleague.id
