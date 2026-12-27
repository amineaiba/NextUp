import uuid

from httpx import AsyncClient
from sqlalchemy import func, update

from app.core.db import async_session
from app.models import Queue
from tests.conftest import SignUpOwner
from tests.room import join, press_next, set_up_room


async def _open_queue(client: AsyncClient, name: str) -> str:
    service = (await client.post("/services", json={"name": name})).json()
    response = await client.post(f"/services/{service['id']}/queue")
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _expire(queue_id: str) -> None:
    day_ago = func.now() - func.make_interval(0, 0, 0, 0, 24)
    async with async_session() as db:
        await db.execute(
            update(Queue)
            .where(Queue.id == uuid.UUID(queue_id))
            .values(opened_at=day_ago)
        )
        await db.commit()


async def test_the_display_shows_every_live_queue_of_one_business(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    entries = [await join(client, ids["queue"], "Secret Name") for _ in range(3)]
    await press_next(client, ids["counter"], None)
    stopped = await _open_queue(client, "Analysis")
    await client.post(f"/queues/{stopped}/stop")
    await client.post(f"/queues/{await _open_queue(client, 'Ended')}/end")
    await _expire(await _open_queue(client, "Expired"))
    await sign_up_owner(business_name="Other Clinic")
    await set_up_room(client)
    client.cookies.clear()

    response = await client.get(f"/public/businesses/{owner['business_id']}/display")

    assert response.status_code == 200, response.text
    display = response.json()
    [called] = display["queues"][1]["called"]
    assert called.pop("called_at")
    assert display == {
        "name": "Test Clinic",
        "queues": [
            {"id": stopped, "service_name": "Analysis", "waiting": 0, "called": []},
            {
                "id": ids["queue"],
                "service_name": "Consultation",
                "waiting": 2,
                "called": [{"ticket_number": 1, "counter_label": "Room 1"}],
            },
        ],
    }
    assert "Secret Name" not in response.text
    assert not any(entry in response.text for entry in entries)


async def test_the_latest_call_comes_first(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    for _ in range(3):
        await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)
    url = f"/services/{ids['service']}/counters"
    room_2 = (await client.post(url, json={"label": "Room 2"})).json()["id"]
    await client.post(f"/counters/{room_2}/hold", json={"take_over": False})
    await press_next(client, room_2, None)

    display = await client.get(f"/public/businesses/{owner['business_id']}/display")

    [queue] = display.json()["queues"]
    assert queue["waiting"] == 1
    assert [(c["ticket_number"], c["counter_label"]) for c in queue["called"]] == [
        (2, "Room 2"),
        (1, "Room 1"),
    ]


async def test_an_unknown_business_has_no_display(client: AsyncClient):
    response = await client.get(f"/public/businesses/{uuid.uuid4()}/display")

    assert (response.status_code, response.json()) == (
        404,
        {"detail": "Business not found"},
    )
