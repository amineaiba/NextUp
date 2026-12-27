import uuid

from httpx import AsyncClient

from tests.conftest import SignUpOwner


async def _create_service(client: AsyncClient, name: str = "Consultation") -> str:
    response = await client.post("/services", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create(client: AsyncClient, service_id: str, label: str) -> dict:
    response = await client.post(
        f"/services/{service_id}/counters", json={"label": label}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def _list(client: AsyncClient, service_id: str) -> list[dict]:
    response = await client.get(f"/services/{service_id}/counters")
    assert response.status_code == 200, response.text
    return response.json()


async def test_owner_creates_and_lists_counters_of_a_service(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id = await _create_service(client)
    other_service_id = await _create_service(client, "X-ray")

    second = await _create(client, service_id, " Room 2 ")
    first = await _create(client, service_id, "Room 1")
    await _create(client, other_service_id, "Scanner")

    assert second == {
        "id": second["id"],
        "label": "Room 2",
        "is_active": True,
        "held_by": None,
    }
    assert await _list(client, service_id) == [first, second]


async def test_owner_renames_a_counter(client: AsyncClient, sign_up_owner: SignUpOwner):
    await sign_up_owner()
    service_id = await _create_service(client)
    counter = await _create(client, service_id, "Room 1")

    response = await client.patch(
        f"/counters/{counter['id']}", json={"label": " Room A "}
    )

    renamed = {**counter, "label": "Room A"}
    assert (response.status_code, response.json()) == (200, renamed)
    assert await _list(client, service_id) == [renamed]


async def test_owner_turns_a_counter_off_and_on_again(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id = await _create_service(client)
    counter = await _create(client, service_id, "Room 1")

    for is_active in (False, True):
        response = await client.patch(
            f"/counters/{counter['id']}", json={"is_active": is_active}
        )

        changed = {**counter, "is_active": is_active}
        assert (response.status_code, response.json()) == (200, changed)
        assert await _list(client, service_id) == [changed]


async def test_a_change_leaves_missing_and_null_fields_alone(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id = await _create_service(client)
    counter = await _create(client, service_id, "Room 1")

    for body in ({}, {"label": None, "is_active": None}):
        response = await client.patch(f"/counters/{counter['id']}", json=body)

        assert (response.status_code, response.json()) == (200, counter)

    assert await _list(client, service_id) == [counter]


async def test_ids_of_another_business_are_not_found(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    their_service_id = await _create_service(client)
    their_counter = await _create(client, their_service_id, "Room 1")
    await sign_up_owner()
    calls = [
        ("GET", "/services/{}/counters", None, their_service_id, "Service"),
        (
            "POST",
            "/services/{}/counters",
            {"label": "Mine"},
            their_service_id,
            "Service",
        ),
        ("PATCH", "/counters/{}", {"label": "Mine"}, their_counter["id"], "Counter"),
    ]

    for method, path, body, their_id, what in calls:
        for row_id in (their_id, str(uuid.uuid4())):
            response = await client.request(method, path.format(row_id), json=body)

            assert response.status_code == 404
            assert response.json() == {"detail": f"{what} not found"}

    await client.post("/auth/login", json=owner)
    assert await _list(client, their_service_id) == [their_counter]
