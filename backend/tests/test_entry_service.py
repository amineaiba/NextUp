import asyncio
import uuid

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import AlreadyInQueue, EntryNotFound
from app.models import Queue, QueueEntry
from app.models.enums import EntryStatus
from app.services import entry_service

PEOPLE = 10


async def test_concurrent_joins_never_share_a_number_or_a_place(
    session: AsyncSession, open_queue: Queue
):
    """The L8 lesson: one UPDATE ... RETURNING gives every joiner their own."""
    connected = asyncio.Barrier(PEOPLE)

    async def join(number: int) -> None:
        async with async_session() as db:
            await db.connection()
            await connected.wait()
            await entry_service.join_queue(db, open_queue.id, f"p{number}@test.dev")

    await asyncio.gather(*(join(number) for number in range(PEOPLE)))

    saved = select(QueueEntry.ticket_number, QueueEntry.place).where(
        QueueEntry.queue_id == open_queue.id
    )
    async with async_session() as db:
        rows = [tuple(row) for row in await db.execute(saved)]
    assert sorted(rows) == [(n, n) for n in range(1, PEOPLE + 1)]


async def test_people_ahead_is_counted_by_place(
    session: AsyncSession, open_queue: Queue
):
    first, second, third = [
        await entry_service.join_queue(session, open_queue.id, f"{who}@test.dev")
        for who in ("first", "second", "third")
    ]
    await session.execute(
        update(QueueEntry).where(QueueEntry.id == first.id).values(place=4)
    )
    await session.commit()

    seen = [
        await entry_service.get_place(session, entry.id)
        for entry in (first, second, third)
    ]

    assert [(place.ticket_number, place.people_ahead) for place in seen] == [
        (1, 2),
        (2, 0),
        (3, 1),
    ]
    assert {place.status for place in seen} == {EntryStatus.WAITING}


async def test_the_place_of_an_unknown_entry_is_not_found(session: AsyncSession):
    with pytest.raises(EntryNotFound):
        await entry_service.get_place(session, uuid.uuid4())


async def test_same_email_in_other_case_is_a_duplicate(
    session: AsyncSession, open_queue: Queue
):
    await entry_service.join_queue(session, open_queue.id, "a@test.dev")

    with pytest.raises(AlreadyInQueue):
        await entry_service.join_queue(session, open_queue.id, "A@test.dev")


async def test_duplicate_join_does_not_burn_a_number(
    session: AsyncSession, open_queue: Queue
):
    # Read once: the rollback inside join_queue expires open_queue.
    queue_id = open_queue.id
    await entry_service.join_queue(session, queue_id, "first@test.dev")

    with pytest.raises(AlreadyInQueue):
        await entry_service.join_queue(session, queue_id, "first@test.dev")

    second = await entry_service.join_queue(session, queue_id, "second@test.dev")
    assert (second.ticket_number, second.place) == (2, 2)
