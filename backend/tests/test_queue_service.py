import asyncio
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.db import engine
from app.core.exceptions import (
    AlreadyInQueue,
    CounterNotFound,
    EntryNotCallable,
    EntryNotFound,
    NoOneWaiting,
)
from app.models import Counter, Queue, QueueEntry, Service
from app.models.enums import EntryStatus
from app.services import queue_service

CONCURRENT_JOINS = 20
CONCURRENT_CALLS = 10


async def _join_with_own_session(queue_id, email: str) -> QueueEntry:
    # Each concurrent request gets its own session, same as get_db does per
    # real request. Sharing one session across concurrent tasks is not safe.
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        return await queue_service.join_queue(db, queue_id, email)


async def _call_with_own_session(
    queue_id: uuid.UUID, counter_id: uuid.UUID
) -> QueueEntry:
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        return await queue_service.call_next(db, queue_id, counter_id)


async def _add_counter(
    session: AsyncSession, service_id: uuid.UUID, is_active: bool = True
) -> uuid.UUID:
    counter = Counter(label="Extra", service_id=service_id, is_active=is_active)
    session.add(counter)
    await session.commit()
    return counter.id


async def _assert_counter_refused(
    session: AsyncSession, queue_id: uuid.UUID, counter_id: uuid.UUID
) -> None:
    entry = await queue_service.join_queue(session, queue_id, "first@test.dev")

    with pytest.raises(CounterNotFound):
        await queue_service.call_next(session, queue_id, counter_id)

    info = await queue_service.get_position(session, entry.id)
    assert info.status == EntryStatus.WAITING


async def test_concurrent_joins_never_collide_on_position(
    session: AsyncSession, open_queue: Queue
):
    """The L8 lesson: UPDATE ... RETURNING must give every joiner a distinct
    position, even when they all arrive at once."""
    entries = await asyncio.gather(
        *(
            _join_with_own_session(open_queue.id, f"racer{i}@test.dev")
            for i in range(CONCURRENT_JOINS)
        )
    )

    positions = sorted(entry.position for entry in entries)
    assert positions == list(range(1, CONCURRENT_JOINS + 1))

    rows = (
        await session.execute(
            select(QueueEntry.position)
            .where(QueueEntry.queue_id == open_queue.id)
            .group_by(QueueEntry.position)
            .having(func.count() > 1)
        )
    ).all()
    assert rows == []


async def test_position_counts_people_waiting_ahead(
    session: AsyncSession, open_queue: Queue
):
    await queue_service.join_queue(session, open_queue.id, "first@test.dev")
    await queue_service.join_queue(session, open_queue.id, "second@test.dev")
    third = await queue_service.join_queue(session, open_queue.id, "third@test.dev")

    info = await queue_service.get_position(session, third.id)

    assert info.position == 3
    assert info.status == EntryStatus.WAITING
    assert info.people_ahead == 2


async def test_called_person_stops_counting_as_ahead(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    first = await queue_service.join_queue(session, open_queue.id, "first@test.dev")
    await queue_service.join_queue(session, open_queue.id, "second@test.dev")
    third = await queue_service.join_queue(session, open_queue.id, "third@test.dev")

    await queue_service.call_next(session, open_queue.id, counter_id)

    assert (await queue_service.get_position(session, third.id)).people_ahead == 1
    called = await queue_service.get_position(session, first.id)
    assert called.status == EntryStatus.CALLED
    assert called.people_ahead == 0


async def test_get_position_unknown_entry_raises(session: AsyncSession):
    with pytest.raises(EntryNotFound):
        await queue_service.get_position(session, uuid.uuid4())


async def test_call_next_refuses_unknown_counter(
    session: AsyncSession, open_queue: Queue
):
    await _assert_counter_refused(session, open_queue.id, uuid.uuid4())


async def test_call_next_refuses_counter_of_another_service(
    session: AsyncSession, open_queue: Queue
):
    # Same business on purpose: sharing a business is not enough.
    own_service = await session.get(Service, open_queue.service_id)
    other_service = Service(name="Pharmacy", business_id=own_service.business_id)
    session.add(other_service)
    await session.commit()
    counter_id = await _add_counter(session, other_service.id)

    await _assert_counter_refused(session, open_queue.id, counter_id)


async def test_call_next_refuses_inactive_counter(
    session: AsyncSession, open_queue: Queue
):
    counter_id = await _add_counter(session, open_queue.service_id, is_active=False)

    await _assert_counter_refused(session, open_queue.id, counter_id)


async def test_same_email_in_other_case_is_a_duplicate(
    session: AsyncSession, open_queue: Queue
):
    await queue_service.join_queue(session, open_queue.id, "a@test.dev")

    with pytest.raises(AlreadyInQueue):
        await queue_service.join_queue(session, open_queue.id, "A@test.dev")


async def test_duplicate_join_does_not_burn_a_position(
    session: AsyncSession, open_queue: Queue
):
    # Read once: the rollback inside join_queue expires open_queue.
    queue_id = open_queue.id
    await queue_service.join_queue(session, queue_id, "first@test.dev")

    with pytest.raises(AlreadyInQueue):
        await queue_service.join_queue(session, queue_id, "first@test.dev")

    second = await queue_service.join_queue(session, queue_id, "second@test.dev")
    assert second.position == 2


async def test_counters_calling_at_once_get_different_people(
    session: AsyncSession, open_queue: Queue
):
    # Ten counters, not two: two calls rarely overlap, so a missing lock
    # would pass most of the time.
    counter_ids = [
        await _add_counter(session, open_queue.service_id)
        for _ in range(CONCURRENT_CALLS)
    ]
    joined = [
        await queue_service.join_queue(session, open_queue.id, f"p{i}@test.dev")
        for i in range(CONCURRENT_CALLS)
    ]

    called = await asyncio.gather(
        *(_call_with_own_session(open_queue.id, c) for c in counter_ids)
    )

    assert {entry.id for entry in called} == {entry.id for entry in joined}


async def test_call_next_on_empty_queue_raises(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    with pytest.raises(NoOneWaiting):
        await queue_service.call_next(session, open_queue.id, counter_id)


async def test_mark_done_finishes_a_called_person_only_once(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    entry = await queue_service.join_queue(session, open_queue.id, "first@test.dev")
    await queue_service.call_next(session, open_queue.id, counter_id)

    await queue_service.mark_done(session, entry.id)

    info = await queue_service.get_position(session, entry.id)
    assert info.status == EntryStatus.DONE
    with pytest.raises(EntryNotCallable):
        await queue_service.mark_done(session, entry.id)


async def test_mark_done_refuses_a_waiting_person(
    session: AsyncSession, open_queue: Queue
):
    entry = await queue_service.join_queue(session, open_queue.id, "first@test.dev")

    with pytest.raises(EntryNotCallable):
        await queue_service.mark_done(session, entry.id)

    info = await queue_service.get_position(session, entry.id)
    assert info.status == EntryStatus.WAITING
