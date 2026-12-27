"""Staff add a client who has no phone, and remove an entry."""

import uuid

from httpx import AsyncClient, Response
from sqlalchemy import select

from app.core.db import async_session
from app.models import QueueEntry, QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import LogInStaff, SignUpOwner
from tests.room import join, place, press, press_next, set_up_room


async def _add(client: AsyncClient, queue_id: str, name: str) -> Response:
    return await client.post(f"/queues/{queue_id}/entries", json={"name": name})


async def _events(entry_id: str) -> list[tuple]:
    stmt = (
        select(QueueEvent.event_type, QueueEvent.account_id)
        .where(QueueEvent.queue_entry_id == uuid.UUID(entry_id))
        .order_by(QueueEvent.created_at)
    )
    async with async_session() as db:
        return [tuple(row) for row in await db.execute(stmt)]


async def test_staff_add_a_client_and_get_the_next_ticket(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    await join(client, ids["queue"])
    await log_in_staff(owner["business_id"])
    staff = (await client.get("/auth/me")).json()

    added = await _add(client, ids["queue"], "  Yacine ")

    assert added.status_code == 201, added.text
    entry = added.json()
    assert entry == {
        "id": entry["id"],
        "ticket_number": 2,
        "status": "waiting",
        "name": "Yacine",
    }
    assert await place(client, entry["id"]) == (2, "waiting", 1)
    async with async_session() as db:
        saved = await db.get(QueueEntry, uuid.UUID(entry["id"]))
    assert saved.phone_hash is None
    assert await _events(entry["id"]) == [
        (QueueEventType.ADDED, uuid.UUID(staff["id"]))
    ]


async def test_nobody_is_added_to_a_stopped_queue(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    await client.post(f"/queues/{ids['queue']}/stop")

    refused = await _add(client, ids["queue"], "Yacine")

    assert (refused.status_code, refused.json()) == (
        409,
        {"detail": "The queue is not in a state that allows this"},
    )
    assert (await client.get(f"/queues/{ids['queue']}/entries")).json() == []


async def test_adding_is_closed_to_strangers(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    await sign_up_owner()

    refused = await _add(client, ids["queue"], "Yacine")
    assert (refused.status_code, refused.json()) == (
        404,
        {"detail": "Queue not found"},
    )
    client.cookies.clear()
    assert (await _add(client, ids["queue"], "Yacine")).status_code == 401


async def _remove(client: AsyncClient, entry_id: str) -> Response:
    return await client.post(f"/entries/{entry_id}/remove")


async def test_staff_remove_a_waiting_a_called_and_an_out_client(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    counter = ids["counter"]
    out, called, waiting, after = [await join(client, ids["queue"]) for _ in range(4)]
    await press_next(client, counter, None)
    await press(client, counter, "no-show", entry_id=out)
    await press(client, counter, "call", entry_id=out, finishes=None)
    await press(client, counter, "no-show", entry_id=out)
    await press_next(client, counter, None)

    for entry_id in (waiting, called, out):
        removed = await _remove(client, entry_id)
        assert (removed.status_code, removed.json()["status"]) == (200, "removed")

    # The counter is free: Next with nothing to finish calls the one left.
    assert await press_next(client, counter, None) == (200, after)
    seen = (await client.get(f"/queues/{ids['queue']}/entries")).json()
    assert [entry["id"] for entry in seen] == [after]
    assert (await _events(waiting))[-1] == (
        QueueEventType.REMOVED,
        uuid.UUID(owner["id"]),
    )


async def test_only_a_client_still_there_can_be_removed(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    served, gone, removed = [await join(client, ids["queue"]) for _ in range(3)]
    await client.post(f"/public/entries/{gone}/leave")
    await _remove(client, removed)
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], served)

    for entry_id in (served, gone, removed):
        response = await _remove(client, entry_id)
        assert (response.status_code, response.json()) == (
            409,
            {"detail": "This client cannot be removed"},
        )


async def test_removing_is_closed_to_strangers(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    entry_id = await join(client, ids["queue"])
    await sign_up_owner()

    for unknown in (entry_id, str(uuid.uuid4())):
        response = await _remove(client, unknown)
        assert (response.status_code, response.json()) == (
            404,
            {"detail": "Entry not found"},
        )
    client.cookies.clear()
    assert (await _remove(client, entry_id)).status_code == 401
    assert await place(client, entry_id) == (1, "waiting", 0)
