"""Next: finish the client at the counter, call the first one waiting."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.db import async_session
from app.models import QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import LogInStaff, SignUpOwner
from tests.room import entry_state, join, press_next, set_up_room

NO_QUEUE = (409, "This service has no queue right now")


async def test_next_finishes_the_current_client_and_calls_the_next(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first = await join(client, ids["queue"], "Amel")
    second = await join(client, ids["queue"])

    called = await client.post(
        f"/counters/{ids['counter']}/next", json={"finishes": None}
    )

    assert called.status_code == 200, called.text
    assert called.json() == {
        "id": first,
        "ticket_number": 1,
        "status": "called",
        "name": "Amel",
    }
    assert await press_next(client, ids["counter"], first) == (200, second)
    assert await entry_state(client, first) == "done"
    assert await entry_state(client, second) == "called"


async def test_next_with_nobody_waiting_still_finishes_the_client(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    last = await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)

    assert await press_next(client, ids["counter"], last) == (200, None)
    assert await entry_state(client, last) == "done"
    assert await press_next(client, ids["counter"], None) == (200, None)


async def test_an_old_or_wrong_finishes_changes_nothing(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first, second, third = [await join(client, ids["queue"]) for _ in range(3)]
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], first)

    for finishes in (first, None, third, str(uuid.uuid4())):
        assert await press_next(client, ids["counter"], finishes) == (200, second)

    assert await entry_state(client, second) == "called"
    assert await entry_state(client, third) == "waiting"


async def test_next_must_say_what_it_finishes(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)

    response = await client.post(f"/counters/{ids['counter']}/next", json={})

    assert response.status_code == 422


async def test_a_stopped_queue_still_calls(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    waiting = await join(client, ids["queue"])
    await client.post(f"/queues/{ids['queue']}/stop")

    assert await press_next(client, ids["counter"], None) == (200, waiting)


async def test_a_client_left_from_an_ended_queue_is_finished_first(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called, waiting = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await client.post(f"/queues/{ids['queue']}/end")
    opened = await client.post(f"/services/{ids['service']}/queue")
    newcomer = await join(client, opened.json()["id"])

    assert await press_next(client, ids["counter"], None) == (200, called)
    assert await press_next(client, ids["counter"], called) == (200, newcomer)
    assert await entry_state(client, called) == "done"
    assert await entry_state(client, waiting) == "waiting"


async def test_an_ended_queue_finishes_its_client_and_calls_nobody(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called, waiting = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await client.post(f"/queues/{ids['queue']}/end")

    assert await press_next(client, ids["counter"], called) == (200, None)
    assert await entry_state(client, called) == "done"
    # The second tap of a double tap is not an error.
    assert await press_next(client, ids["counter"], called) == (200, None)
    assert await press_next(client, ids["counter"], None) == NO_QUEUE
    assert await entry_state(client, waiting) == "waiting"


async def test_only_the_holder_can_press_next(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    first, second = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await log_in_staff(owner["business_id"])

    refused = await press_next(client, ids["counter"], first)

    assert refused == (403, "You do not hold this counter")
    assert await entry_state(client, first) == "called"

    # Taking the counter over keeps the client who is there.
    await client.post(f"/counters/{ids['counter']}/hold", json={"take_over": True})
    assert await entry_state(client, first) == "called"
    assert await press_next(client, ids["counter"], None) == (200, first)
    assert await press_next(client, ids["counter"], first) == (200, second)


async def test_next_is_closed_to_strangers(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    await sign_up_owner()
    assert await press_next(client, ids["counter"], None) == (404, "Counter not found")

    client.cookies.clear()
    assert await press_next(client, ids["counter"], None) == (401, "Not logged in")


async def test_each_done_and_each_call_is_logged_in_order(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    first, second = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], first)
    # A double tap leaves no event.
    await press_next(client, ids["counter"], first)

    stmt = (
        select(
            QueueEvent.event_type,
            QueueEvent.queue_entry_id,
            QueueEvent.counter_id,
            QueueEvent.account_id,
        )
        .where(
            QueueEvent.queue_id == uuid.UUID(ids["queue"]),
            QueueEvent.event_type.in_([QueueEventType.CALLED, QueueEventType.DONE]),
        )
        .order_by(QueueEvent.created_at)
    )
    async with async_session() as db:
        events = [tuple(row) for row in await db.execute(stmt)]
    who_and_where = (uuid.UUID(ids["counter"]), uuid.UUID(owner["id"]))
    assert events == [
        (QueueEventType.CALLED, uuid.UUID(first), *who_and_where),
        (QueueEventType.DONE, uuid.UUID(first), *who_and_where),
        (QueueEventType.CALLED, uuid.UUID(second), *who_and_where),
    ]


@pytest.mark.parametrize("path", ["/queues/{}/call-next", "/entries/{}/done"])
async def test_the_old_calling_endpoints_are_gone(client: AsyncClient, path: str):
    response = await client.post(path.format(uuid.uuid4()), json={})

    assert response.json() == {"detail": "Not Found"}
