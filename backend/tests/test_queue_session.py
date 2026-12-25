import uuid

import pytest
from httpx import AsyncClient, Response

from tests.conftest import LogInStaff, SignUpOwner

WRONG_STATE = "The queue is not in a state that allows this"


async def _service(client: AsyncClient) -> str:
    response = await client.post("/services", json={"name": "Consultation"})
    return response.json()["id"]


async def test_staff_open_a_queue_and_find_it(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    service_id = await _service(client)
    await log_in_staff(owner["business_id"])

    opened = await client.post(f"/services/{service_id}/queue")

    assert opened.status_code == 201, opened.text
    assert opened.json() == {
        "id": opened.json()["id"],
        "service_id": service_id,
        "status": "open",
    }
    live = await client.get(f"/services/{service_id}/queue")
    assert (live.status_code, live.json()) == (200, opened.json())


async def _open(client: AsyncClient, service_id: str) -> str:
    response = await client.post(f"/services/{service_id}/queue")
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _join(client: AsyncClient, queue_id: str) -> Response:
    body = {"email": f"{uuid.uuid4()}@test.dev"}
    return await client.post(f"/queues/{queue_id}/join", json=body)


async def _change(client: AsyncClient, queue_id: str, action: str) -> tuple:
    response = await client.post(f"/queues/{queue_id}/{action}")
    body = response.json()
    return response.status_code, body.get("status", body.get("detail"))


async def test_a_stopped_queue_takes_no_joins_until_it_is_opened_again(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    queue_id = await _open(client, await _service(client))
    assert (await _join(client, queue_id)).json()["ticket_number"] == 1

    assert await _change(client, queue_id, "stop") == (200, "stopped")
    assert (await _join(client, queue_id)).status_code == 404

    assert await _change(client, queue_id, "reopen") == (200, "open")
    assert (await _join(client, queue_id)).json()["ticket_number"] == 2


async def test_an_ended_queue_stays_ended_and_the_next_one_starts_at_1(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id = await _service(client)
    queue_id = await _open(client, service_id)
    await _join(client, queue_id)

    assert await _change(client, queue_id, "end") == (200, "ended")

    for action in ("stop", "reopen", "end"):
        assert await _change(client, queue_id, action) == (409, WRONG_STATE), action
    assert (await _join(client, queue_id)).status_code == 404
    assert (await client.get(f"/services/{service_id}/queue")).status_code == 404

    second = await _open(client, service_id)
    assert (await _join(client, second)).json()["ticket_number"] == 1


@pytest.mark.parametrize("state", ["open", "stopped"])
async def test_a_service_with_a_live_queue_refuses_a_second_one(
    client: AsyncClient, sign_up_owner: SignUpOwner, state: str
):
    await sign_up_owner()
    service_id = await _service(client)
    queue_id = await _open(client, service_id)
    if state == "stopped":
        await _change(client, queue_id, "stop")

    response = await client.post(f"/services/{service_id}/queue")

    assert response.status_code == 409
    assert response.json() == {"detail": "This service already has a queue"}
