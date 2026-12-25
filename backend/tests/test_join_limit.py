from httpx import AsyncClient, Response

from tests.conftest import SignUpOwner
from tests.room import join, set_up_room


async def _join_again(client: AsyncClient, queue_id: str) -> Response:
    return await client.post(f"/public/queues/{queue_id}/join", json={"name": "Lina"})


async def test_the_twenty_first_join_of_a_network_is_refused(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    for _ in range(19):
        await join(client, ids["queue"])
    entry_id = await join(client, ids["queue"])

    # A phone that is already in the queue still gets its entry back.
    mine = await _join_again(client, ids["queue"])
    client.cookies.delete("phone")
    refused = await _join_again(client, ids["queue"])

    assert (mine.status_code, mine.json()["id"]) == (200, entry_id)
    assert refused.status_code == 429
    assert 0 < int(refused.headers["Retry-After"]) <= 60


async def test_coming_back_does_not_count_as_a_join(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    await join(client, ids["queue"])
    for _ in range(25):
        assert (await _join_again(client, ids["queue"])).status_code == 200

    for _ in range(19):
        await join(client, ids["queue"])
