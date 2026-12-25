import uuid

import pytest
from httpx import AsyncClient

from tests.conftest import LogInStaff, SignUpOwner

CHANGES = [
    ("POST", "/services", {"name": "Mine"}),
    ("PATCH", "/services/{service}", {"name": "Mine"}),
    ("POST", "/services/{service}/counters", {"label": "Mine"}),
    ("PATCH", "/counters/{counter}", {"label": "Mine", "is_active": False}),
]
LISTS = [
    ("GET", "/services", None),
    ("GET", "/services/{service}/counters", None),
]


async def _set_up(client: AsyncClient) -> dict[str, str]:
    service = (await client.post("/services", json={"name": "Consultation"})).json()
    counter = await client.post(
        f"/services/{service['id']}/counters", json={"label": "Room 1"}
    )
    return {"service": service["id"], "counter": counter.json()["id"]}


async def _lists(client: AsyncClient, ids: dict[str, str]) -> list:
    return [(await client.get(path.format(**ids))).json() for _, path, _ in LISTS]


async def test_staff_can_look_but_not_change(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await _set_up(client)
    before = await _lists(client, ids)
    await log_in_staff(owner["business_id"])

    for method, path, body in CHANGES:
        response = await client.request(method, path.format(**ids), json=body)

        assert response.status_code == 403, path
        assert response.json() == {"detail": "Only the owner can do this"}

    for method, path, _ in LISTS:
        assert (await client.request(method, path.format(**ids))).status_code == 200
    assert await _lists(client, ids) == before


@pytest.mark.parametrize(("method", "path", "body"), CHANGES + LISTS)
async def test_every_endpoint_needs_a_login(
    client: AsyncClient, method: str, path: str, body: dict | None
):
    url = path.format(service=uuid.uuid4(), counter=uuid.uuid4())

    response = await client.request(method, url, json=body)

    assert (response.status_code, response.json()) == (401, {"detail": "Not logged in"})


@pytest.mark.parametrize("value", ["   ", "a" * 81, "nul\x00", None])
async def test_names_and_labels_have_1_to_80_characters(
    client: AsyncClient, sign_up_owner: SignUpOwner, value: str | None
):
    await sign_up_owner()
    ids = await _set_up(client)
    before = await _lists(client, ids)

    for method, path, body in CHANGES:
        # A null in a counter change means "keep it", tested with the counters.
        if value is None and path.startswith("/counters"):
            continue
        bad = {key: value for key in body if key != "is_active"}
        response = await client.request(method, path.format(**ids), json=bad)

        assert response.status_code == 422, path

    assert await _lists(client, ids) == before


async def test_a_name_of_80_characters_is_accepted(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()

    response = await client.post("/services", json={"name": f" {'a' * 80} "})

    assert (response.status_code, response.json()["name"]) == (201, "a" * 80)
