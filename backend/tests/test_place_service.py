import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Queue, QueueEntry
from app.models.enums import EntryStatus
from app.services import joining_service, place_service


async def test_people_ahead_is_counted_by_place(
    session: AsyncSession, open_queue: Queue
):
    first, second, third = [
        (
            await joining_service.join_queue(
                session, open_queue.id, "Lina", str(uuid.uuid4()), str(uuid.uuid4())
            )
        )[0]
        for _ in range(3)
    ]
    await session.execute(
        update(QueueEntry).where(QueueEntry.id == first.id).values(place=4)
    )
    await session.commit()

    seen = [
        await place_service.get_place(session, entry.id)
        for entry in (first, second, third)
    ]

    assert [(place.ticket_number, place.people_ahead) for place in seen] == [
        (1, 2),
        (2, 0),
        (3, 1),
    ]
    assert {place.status for place in seen} == {EntryStatus.WAITING}
