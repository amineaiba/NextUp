"""A client joins by name, comes back with their link, and leaves."""

import uuid

import pytest
from httpx import AsyncClient, Response

from tests.conftest import SignUpOwner
from tests.room import join, press_next, set_up_room


async def test_a_client_joins_with_a_name_and_follows_their_place(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    await join(client, ids["queue"], "Amel")
    client.cookies.clear()

    joined = await client.post(
        f"/public/queues/{ids['queue']}/join", json={"name": "  Karim  "}
    )

    assert joined.status_code == 201, joined.text
    entry_id = joined.json()["id"]
    assert joined.json() == {"id": entry_id, "ticket_number": 2, "status": "waiting"}
    seen = await client.get(f"/public/entries/{entry_id}")
    assert seen.json() == {
        "id": entry_id,
        "ticket_number": 2,
        "status": "waiting",
        "people_ahead": 1,
        "no_show_count": 0,
        "queue_status": "open",
        "business_id": owner["business_id"],
        "business_name": "Test Clinic",
        "service_id": ids["service"],
        "service_name": "Consultation",
        "counter_label": None,
    }


async def test_a_called_client_sees_the_counter(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    entry_id = await join(client, ids["queue"])

    await press_next(client, ids["counter"], None)
    called = (await client.get(f"/public/entries/{entry_id}")).json()
    await press_next(client, ids["counter"], entry_id)
    done = (await client.get(f"/public/entries/{entry_id}")).json()

    assert (called["status"], called["counter_label"]) == ("called", "Room 1")
    assert (done["status"], done["counter_label"]) == ("done", None)


async def test_an_unknown_entry_is_not_found(client: AsyncClient):
    response = await client.get(f"/public/entries/{uuid.uuid4()}")

    assert (response.status_code, response.json()) == (
        404,
        {"detail": "Entry not found"},
    )


async def _join_again(client: AsyncClient, queue_id: str, name: str) -> Response:
    return await client.post(f"/public/queues/{queue_id}/join", json={"name": name})


async def test_the_first_join_gives_the_phone_a_cookie_for_a_year(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)

    first = await _join_again(client, ids["queue"], "Karim")
    second = await _join_again(client, ids["queue"], "Karim")

    cookie = first.headers["set-cookie"].lower()
    for part in ("phone=", "httponly", "samesite=lax", "secure", "max-age=31536000"):
        assert part in cookie
    assert "set-cookie" not in second.headers


async def test_the_same_phone_gets_its_entry_back(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first = await _join_again(client, ids["queue"], "Karim")

    again = await _join_again(client, ids["queue"], "Someone else")
    await press_next(client, ids["counter"], None)
    called = await _join_again(client, ids["queue"], "Karim")

    assert (again.status_code, again.json()) == (200, first.json())
    assert (called.status_code, called.json()["id"]) == (200, first.json()["id"])


async def test_a_served_client_can_join_again(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    first = (await _join_again(client, ids["queue"], "Karim")).json()["id"]
    await press_next(client, ids["counter"], None)
    await press_next(client, ids["counter"], first)

    second = await _join_again(client, ids["queue"], "Karim")

    assert (second.status_code, second.json()["ticket_number"]) == (201, 2)


@pytest.mark.parametrize("name", ["", "   ", "x" * 81, "a\x00b"])
async def test_a_bad_name_is_refused(client: AsyncClient, name: str):
    response = await _join_again(client, str(uuid.uuid4()), name)

    assert response.status_code == 422
