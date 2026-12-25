import asyncio
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.models import Queue, QueueEntry
from app.models.enums import EntryStatus
from app.services import entry_service

PEOPLE = 10


async def _join(
    db: AsyncSession, queue_id: uuid.UUID, phone: str, address: str | None = None
) -> tuple:
    address = address or str(uuid.uuid4())
    return await entry_service.join_queue(db, queue_id, "Lina", phone, address)


async def _saved(queue_id: uuid.UUID) -> list[tuple[int, int]]:
    stmt = select(QueueEntry.ticket_number, QueueEntry.place).where(
        QueueEntry.queue_id == queue_id
    )
    async with async_session() as db:
        return sorted(tuple(row) for row in await db.execute(stmt))


async def _join_together(
    queue_id: uuid.UUID, phones: list[str], address: str | None = None
) -> list[tuple]:
    connected = asyncio.Barrier(len(phones))

    async def join(phone: str) -> tuple:
        async with async_session() as db:
            await db.connection()
            await connected.wait()
            return await _join(db, queue_id, phone, address)

    return await asyncio.gather(*(join(phone) for phone in phones))


async def test_concurrent_joins_never_share_a_number_or_a_place(
    session: AsyncSession, open_queue: Queue
):
    """The L8 lesson: one UPDATE ... RETURNING gives every joiner their own."""
    await _join_together(open_queue.id, [str(uuid.uuid4()) for _ in range(PEOPLE)])

    assert await _saved(open_queue.id) == [(n, n) for n in range(1, PEOPLE + 1)]


async def test_ten_joins_at_once_from_one_phone_give_one_entry(
    session: AsyncSession, open_queue: Queue
):
    queue_id, address = open_queue.id, str(uuid.uuid4())

    results = await _join_together(queue_id, [str(uuid.uuid4())] * PEOPLE, address)

    assert len({entry.id for entry, _ in results}) == 1
    assert sorted(created for _, created in results) == [False] * 9 + [True]
    # A second tap burns no number and no try: 19 more joins still pass.
    async with async_session() as db:
        for _ in range(19):
            await _join(db, queue_id, str(uuid.uuid4()), address)
    assert await _saved(queue_id) == [(n, n) for n in range(1, 21)]


async def test_people_ahead_is_counted_by_place(
    session: AsyncSession, open_queue: Queue
):
    first, second, third = [
        (await _join(session, open_queue.id, str(uuid.uuid4())))[0] for _ in range(3)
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
