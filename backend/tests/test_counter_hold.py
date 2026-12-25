from httpx import AsyncClient, Response

from tests.conftest import LogInStaff, SignUpOwner

COOKIE = "session"


async def _set_up(client: AsyncClient) -> tuple[str, str, str]:
    """A service with two counters, made by the logged-in owner."""
    service = (await client.post("/services", json={"name": "Consultation"})).json()
    url = f"/services/{service['id']}/counters"
    first = (await client.post(url, json={"label": "Room 1"})).json()
    second = (await client.post(url, json={"label": "Room 2"})).json()
    return service["id"], first["id"], second["id"]


def _use(client: AsyncClient, session_token: str) -> None:
    client.cookies.clear()
    client.cookies.set(COOKIE, session_token)


async def _me(client: AsyncClient) -> dict[str, str]:
    """The logged-in account as a counter shows it, and its session."""
    account = (await client.get("/auth/me")).json()
    holder = {"id": account["id"], "name": account["name"]}
    return {"holder": holder, "session": client.cookies[COOKIE]}


async def _hold(
    client: AsyncClient, counter_id: str, take_over: bool = False
) -> Response:
    return await client.post(
        f"/counters/{counter_id}/hold", json={"take_over": take_over}
    )


async def _holders(client: AsyncClient, service_id: str) -> list[dict | None]:
    response = await client.get(f"/services/{service_id}/counters")
    assert response.status_code == 200, response.text
    return [counter["held_by"] for counter in response.json()]


async def test_holding_another_counter_frees_the_first(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id, first, second = await _set_up(client)
    me = (await _me(client))["holder"]

    response = await _hold(client, first)

    assert (response.status_code, response.json()) == (
        200,
        {"id": first, "label": "Room 1", "is_active": True, "held_by": me},
    )
    assert await _holders(client, service_id) == [me, None]

    assert (await _hold(client, second)).status_code == 200
    assert await _holders(client, service_id) == [None, me]

    # Holding your own counter again changes nothing.
    assert (await _hold(client, second)).status_code == 200
    assert await _holders(client, service_id) == [None, me]


async def test_a_held_counter_needs_a_take_over(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    service_id, first, second = await _set_up(client)
    sam = await _me(client)
    await _hold(client, first)
    await log_in_staff(owner["business_id"])
    nadia = await _me(client)
    await _hold(client, second)

    refused = await _hold(client, first)

    assert (refused.status_code, refused.json()) == (
        409,
        {"detail": "Sam Owner holds this counter"},
    )
    assert await _holders(client, service_id) == [sam["holder"], nadia["holder"]]

    assert (await _hold(client, first, take_over=True)).status_code == 200
    assert await _holders(client, service_id) == [nadia["holder"], None]


async def test_only_the_holder_can_leave(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    service_id, first, _ = await _set_up(client)
    sam = await _me(client)
    await _hold(client, first)
    await log_in_staff(owner["business_id"])

    refused = await client.post(f"/counters/{first}/leave")

    assert (refused.status_code, refused.json()) == (
        409,
        {"detail": "You do not hold this counter"},
    )
    assert await _holders(client, service_id) == [sam["holder"], None]

    _use(client, sam["session"])
    response = await client.post(f"/counters/{first}/leave")

    assert (response.status_code, response.json()["held_by"]) == (200, None)
    assert await _holders(client, service_id) == [None, None]
    assert (await client.post(f"/counters/{first}/leave")).status_code == 409


async def test_turning_a_counter_off_frees_it(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id, first, _ = await _set_up(client)
    me = (await _me(client))["holder"]
    await _hold(client, first)

    renamed = await client.patch(f"/counters/{first}", json={"label": "Room 1"})
    assert renamed.json()["held_by"] == me

    off = await client.patch(f"/counters/{first}", json={"is_active": False})

    assert (off.status_code, off.json()["held_by"]) == (200, None)
    assert await _holders(client, service_id) == [None, None]
    for take_over in (False, True):
        refused = await _hold(client, first, take_over)

        assert (refused.status_code, refused.json()) == (
            409,
            {"detail": "This counter is turned off"},
        )


async def test_removing_a_staff_member_frees_their_counter(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    service_id, first, _ = await _set_up(client)
    sam = await _me(client)
    await log_in_staff(owner["business_id"])
    nadia = await _me(client)
    await _hold(client, first)
    _use(client, sam["session"])

    response = await client.delete(f"/staff/{nadia['holder']['id']}")

    assert response.status_code == 204
    assert await _holders(client, service_id) == [None, None]


async def test_counters_of_another_business_are_not_found(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    service_id, theirs, _ = await _set_up(client)
    them = await _me(client)
    await _hold(client, theirs)
    await sign_up_owner()

    responses = [
        await _hold(client, theirs, take_over=True),
        await client.post(f"/counters/{theirs}/leave"),
    ]

    for response in responses:
        assert (response.status_code, response.json()) == (
            404,
            {"detail": "Counter not found"},
        )
    _use(client, them["session"])
    assert await _holders(client, service_id) == [them["holder"], None]


async def test_holding_and_leaving_need_a_login(client: AsyncClient):
    url = "/counters/00000000-0000-0000-0000-000000000000"

    for response in (
        await client.post(f"{url}/hold", json={"take_over": False}),
        await client.post(f"{url}/leave"),
    ):
        assert response.status_code == 401
