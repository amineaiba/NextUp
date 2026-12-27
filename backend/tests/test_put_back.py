"""Put back: undo a wrong call."""

import uuid

from httpx import AsyncClient
from sqlalchemy import select

from app.core.db import async_session
from app.models import QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import SignUpOwner
from tests.room import join, place, press, press_next, set_up_room


async def test_a_put_back_client_gets_the_old_place_and_no_no_show(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    wrong, other = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)

    put_back = await press(client, ids["counter"], "put-back", entry_id=wrong)

    assert put_back == (200, "waiting")
    assert await place(client, wrong) == (1, "waiting", 0)
    assert await place(client, other) == (2, "waiting", 1)
    assert await press_next(client, ids["counter"], None) == (200, wrong)
    # Still their first no-show: they wait again, behind the other one.
    again = await press(client, ids["counter"], "no-show", entry_id=wrong)
    assert again == (200, "waiting")
    assert await place(client, wrong) == (1, "waiting", 1)


async def test_only_the_client_at_the_counter_can_be_put_back(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called = await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], called)

    refused = await press(client, ids["counter"], "put-back", entry_id=called)

    assert refused == (409, "This client is not at your counter")
    assert await place(client, called) == (1, "done", 0)


async def test_put_back_is_closed_to_strangers(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called = await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)
    await sign_up_owner()

    refused = await press(client, ids["counter"], "put-back", entry_id=called)

    assert refused == (404, "Counter not found")
    assert await place(client, called) == (1, "called", 0)


async def test_a_put_back_is_logged(client: AsyncClient, sign_up_owner: SignUpOwner):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    called = await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)
    await press(client, ids["counter"], "put-back", entry_id=called)

    stmt = select(QueueEvent.counter_id, QueueEvent.account_id).where(
        QueueEvent.queue_entry_id == uuid.UUID(called),
        QueueEvent.event_type == QueueEventType.PUT_BACK,
    )
    async with async_session() as db:
        events = [tuple(row) for row in await db.execute(stmt)]
    assert events == [(uuid.UUID(ids["counter"]), uuid.UUID(owner["id"]))]


async def test_a_client_who_was_out_goes_back_out(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    counter = ids["counter"]
    out = await join(client, ids["queue"])
    await press_next(client, counter, None)
    await press(client, counter, "no-show", entry_id=out)
    await press_next(client, counter, None)
    await press(client, counter, "no-show", entry_id=out)
    await press(client, counter, "call", entry_id=out, finishes=None)

    put_back = await press(client, counter, "put-back", entry_id=out)

    assert put_back == (200, "no_show")
    assert await press_next(client, counter, None) == (200, None)
