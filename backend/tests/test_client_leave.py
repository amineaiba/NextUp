import asyncio
import uuid

from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import EntryNotActive
from app.models import Queue, QueueEntry, QueueEvent
from app.models.enums import EntryStatus, QueueEventType
from app.services import (
    calling_service,
    counter_service,
    joining_service,
    leaving_service,
)
from tests.conftest import SignUpOwner
from tests.room import add_staff, entry_state, join, press_next, set_up_room

GONE = (409, {"detail": "You are not in this queue any more"})


async def _leave(client: AsyncClient, entry_id: str) -> Response:
    return await client.post(f"/public/entries/{entry_id}/leave")


async def test_leaving_moves_the_others_up_and_is_logged(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first, second = [await join(client, ids["queue"]) for _ in range(2)]

    left = await _leave(client, first)

    assert (left.status_code, left.json()["status"]) == (200, "left")
    seen = (await client.get(f"/public/entries/{second}")).json()
    assert seen["people_ahead"] == 0
    async with async_session() as db:
        events = await db.scalars(
            select(QueueEvent.event_type).where(
                QueueEvent.queue_entry_id == uuid.UUID(first)
            )
        )
        assert set(events) == {QueueEventType.JOINED, QueueEventType.LEFT}


async def test_a_called_client_can_leave_and_frees_the_counter(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first, second = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)

    assert (await _leave(client, first)).status_code == 200

    assert await press_next(client, ids["counter"], None) == (200, second)
    assert await entry_state(client, first) == "left"


async def test_only_a_waiting_or_called_client_can_leave(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    served, gone = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], served)
    await _leave(client, gone)

    for entry_id in (served, gone):
        response = await _leave(client, entry_id)
        assert (response.status_code, response.json()) == GONE
    assert (await _leave(client, str(uuid.uuid4()))).status_code == 404


async def test_ten_leaves_wait_for_a_next_that_already_started(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    (account,) = await add_staff(session, open_queue, 1)
    async with async_session() as db:
        await counter_service.hold(db, account, counter_id, False)
        entry, _ = await joining_service.join_queue(
            db, open_queue.id, "Lina", str(uuid.uuid4()), str(uuid.uuid4())
        )
        await calling_service.call_next(db, account, counter_id, None)

    async def leave() -> None:
        async with async_session() as db:
            await leaving_service.leave_queue(db, entry.id)

    async with async_session() as calling:
        # Next has the counter but has not finished the client yet.
        await counter_service.require_held(calling, account, counter_id)
        leaving = [asyncio.create_task(leave()) for _ in range(10)]
        done, _ = await asyncio.wait(leaving, timeout=0.5)
        assert not done
        await calling_service.call_next(calling, account, counter_id, entry.id)

    results = await asyncio.gather(*leaving, return_exceptions=True)
    assert [type(result) for result in results] == [EntryNotActive] * 10
    async with async_session() as db:
        status = await db.scalar(
            select(QueueEntry.status).where(QueueEntry.id == entry.id)
        )
    assert status == EntryStatus.DONE
