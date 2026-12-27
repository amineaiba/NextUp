"""Call now: finish the client at the counter, call a chosen one."""

import uuid

from httpx import AsyncClient
from sqlalchemy import select

from app.core.db import async_session
from app.models import QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import SignUpOwner
from tests.room import join, place, press, press_next, set_up_room

CANNOT_CALL = (409, "This client cannot be called")


async def _call(
    client: AsyncClient, counter_id: str, entry_id: str, finishes: str | None
) -> tuple[int, str | None]:
    """The status code, then the entry now at the counter or the error."""
    response = await client.post(
        f"/counters/{counter_id}/call",
        json={"entry_id": entry_id, "finishes": finishes},
    )
    body = response.json()
    return response.status_code, body and body.get("id", body.get("detail"))


async def test_call_now_finishes_the_current_client_and_calls_the_chosen_one(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first, second, third = [await join(client, ids["queue"]) for _ in range(3)]
    await press_next(client, ids["counter"], None)

    assert await _call(client, ids["counter"], third, first) == (200, third)

    assert await place(client, first) == (1, "done", 0)
    assert await place(client, third) == (3, "called", 0)
    assert await place(client, second) == (2, "waiting", 0)


async def test_an_old_finishes_changes_nothing(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first, second = [await join(client, ids["queue"]) for _ in range(2)]
    await _call(client, ids["counter"], second, None)

    # The second tap of a double tap.
    assert await _call(client, ids["counter"], second, None) == (200, second)
    assert await _call(client, ids["counter"], first, None) == (200, second)
    assert await place(client, first) == (1, "waiting", 0)

    # The counter is empty, but the screen still shows a client.
    await press_next(client, ids["counter"], second)
    await press_next(client, ids["counter"], first)
    assert await _call(client, ids["counter"], second, first) == (200, None)
    assert await place(client, second) == (2, "done", 0)


async def test_a_client_who_cannot_be_called_leaves_the_current_one_unfinished(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    elsewhere = await set_up_room(client)
    stranger = await join(client, elsewhere["queue"])
    await sign_up_owner()
    ids = await set_up_room(client)
    done, current = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], done)

    for entry_id in (done, current, stranger, str(uuid.uuid4())):
        assert await _call(client, ids["counter"], entry_id, current) == CANNOT_CALL

    assert await place(client, current) == (2, "called", 0)
    assert await place(client, stranger) == (1, "waiting", 0)


async def test_an_out_client_who_joined_again_cannot_be_called_on_the_old_entry(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    old = await join(client, ids["queue"])
    for _ in range(2):
        await press_next(client, ids["counter"], None)
        await press(client, ids["counter"], "no-show", entry_id=old)
    rejoined = await client.post(
        f"/public/queues/{ids['queue']}/join", json={"name": "Lina"}
    )
    current = await join(client, ids["queue"])
    await _call(client, ids["counter"], current, None)

    refused = await _call(client, ids["counter"], old, current)

    assert refused == (409, "This client already has a new place in the queue")
    assert await place(client, old) == (1, "no_show", 0)
    assert await place(client, rejoined.json()["id"]) == (2, "waiting", 0)
    assert await place(client, current) == (3, "called", 0)


async def test_call_now_needs_a_live_queue(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called, waiting = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await client.post(f"/queues/{ids['queue']}/end")

    refused = await _call(client, ids["counter"], waiting, called)

    assert refused == (409, "This service has no queue right now")
    assert await place(client, called) == (1, "called", 0)


async def test_a_client_who_comes_back_can_be_called_after_two_no_shows(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    late, other = [await join(client, ids["queue"]) for _ in range(2)]

    async def no_show() -> tuple[int, str | None]:
        return await press(client, ids["counter"], "no-show", entry_id=late)

    await press_next(client, ids["counter"], None)
    assert await no_show() == (200, "waiting")
    await press_next(client, ids["counter"], None)
    assert await press_next(client, ids["counter"], other) == (200, late)
    assert await no_show() == (200, "no_show")
    assert await _call(client, ids["counter"], late, None) == (200, late)
    assert await place(client, late) == (1, "called", 0)
    assert await no_show() == (200, "no_show")

    stmt = (
        select(QueueEvent.event_type, QueueEvent.counter_id, QueueEvent.account_id)
        .where(
            QueueEvent.queue_entry_id == uuid.UUID(late),
            QueueEvent.event_type != QueueEventType.JOINED,
        )
        .order_by(QueueEvent.created_at)
    )
    async with async_session() as db:
        events = [tuple(row) for row in await db.execute(stmt)]
    who_and_where = (uuid.UUID(ids["counter"]), uuid.UUID(owner["id"]))
    assert events == [
        (event_type, *who_and_where)
        for event_type in (
            QueueEventType.CALLED,
            QueueEventType.NO_SHOW,
            QueueEventType.CALLED,
            QueueEventType.NO_SHOW,
            QueueEventType.CALLED_OUT_OF_ORDER,
            QueueEventType.NO_SHOW,
        )
    ]
