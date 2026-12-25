"""The queue as staff see it."""

import uuid
from datetime import datetime

from httpx import AsyncClient

from tests.conftest import SignUpOwner
from tests.room import join, press, press_next, set_up_room


async def _view(client: AsyncClient, queue_id: str) -> list[dict]:
    response = await client.get(f"/queues/{queue_id}/entries")
    assert response.status_code == 200, response.text
    return response.json()


async def test_called_come_first_then_waiting_then_out(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    counter = ids["counter"]
    out, served, gone, current, waiting = [
        await join(client, ids["queue"], name)
        for name in ("Omar", "Sara", "Gana", "Celia", "Wail")
    ]
    await client.post(f"/public/entries/{gone}/leave")
    await press_next(client, counter, None)
    await press(client, counter, "no-show", entry_id=out)
    await press(client, counter, "call", entry_id=out, finishes=None)
    await press(client, counter, "no-show", entry_id=out)
    await press_next(client, counter, None)
    await press_next(client, counter, served)

    seen = await _view(client, ids["queue"])

    assert datetime.fromisoformat(seen[0].pop("called_at"))
    assert seen == [
        {
            "id": current,
            "ticket_number": 4,
            "name": "Celia",
            "status": "called",
            "no_show_count": 0,
            "counter_label": "Room 1",
        },
        {
            "id": waiting,
            "ticket_number": 5,
            "name": "Wail",
            "status": "waiting",
            "no_show_count": 0,
            "counter_label": None,
            "called_at": None,
        },
        {
            "id": out,
            "ticket_number": 1,
            "name": "Omar",
            "status": "no_show",
            "no_show_count": 2,
            "counter_label": None,
            "called_at": None,
        },
    ]


async def test_waiting_clients_are_in_place_order(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    late, other = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)
    await press(client, ids["counter"], "no-show", entry_id=late)

    seen = await _view(client, ids["queue"])

    assert [(entry["id"], entry["no_show_count"]) for entry in seen] == [
        (other, 0),
        (late, 1),
    ]


async def test_the_view_is_closed_to_strangers(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    url = f"/queues/{ids['queue']}/entries"
    await sign_up_owner()

    response = await client.get(url)
    assert (response.status_code, response.json()) == (
        404,
        {"detail": "Queue not found"},
    )
    assert (await client.get(f"/queues/{uuid.uuid4()}/entries")).status_code == 404
    client.cookies.clear()
    assert (await client.get(url)).status_code == 401
