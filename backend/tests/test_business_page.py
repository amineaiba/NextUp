import asyncio
import uuid

from httpx import AsyncClient

from tests.conftest import SignUpOwner
from tests.room import join, press_next, set_up_room


async def _service(client: AsyncClient, name: str) -> str:
    return (await client.post("/services", json={"name": name})).json()["id"]


async def test_the_page_shows_only_services_with_an_open_queue(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    for _ in range(3):
        await join(client, ids["queue"], "Secret Name")
    await press_next(client, ids["counter"], None)
    await _service(client, "No queue")
    stopped = await client.post(f"/services/{await _service(client, 'Stopped')}/queue")
    await client.post(f"/queues/{stopped.json()['id']}/stop")
    empty_id = await _service(client, "Analysis")
    empty = await client.post(f"/services/{empty_id}/queue")
    await sign_up_owner()
    await set_up_room(client)
    client.cookies.clear()

    page = await client.get(f"/public/businesses/{owner['business_id']}")

    assert page.status_code == 200, page.text
    assert page.json() == {
        "name": "Test Clinic",
        "services": [
            {
                "id": empty_id,
                "name": "Analysis",
                "queue_id": empty.json()["id"],
                "waiting": 0,
            },
            {
                "id": ids["service"],
                "name": "Consultation",
                "queue_id": ids["queue"],
                "waiting": 2,
            },
        ],
    }


async def test_an_unknown_business_is_not_found(client: AsyncClient):
    response = await client.get(f"/public/businesses/{uuid.uuid4()}")

    assert (response.status_code, response.json()) == (
        404,
        {"detail": "Business not found"},
    )


async def test_a_double_tap_after_the_page_gives_one_entry(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)

    page = await client.get(f"/public/businesses/{owner['business_id']}")
    taps = await asyncio.gather(
        *(
            client.post(f"/public/queues/{ids['queue']}/join", json={"name": "Lina"})
            for _ in range(2)
        )
    )
    reloaded = await client.get(f"/public/businesses/{owner['business_id']}")

    assert "phone=" in page.headers["set-cookie"]
    assert sorted(tap.status_code for tap in taps) == [200, 201]
    assert taps[0].json() == taps[1].json()
    assert "set-cookie" not in reloaded.headers
