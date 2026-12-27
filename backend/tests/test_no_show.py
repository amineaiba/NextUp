"""No-show: the last place the first time, out of the queue the second time."""

import uuid

from httpx import AsyncClient

from tests.conftest import LogInStaff, SignUpOwner
from tests.room import join, place, press, press_next, set_up_room

NOT_HERE = (409, "This client is not at your counter")


async def _no_show(client: AsyncClient, counter_id: str, entry_id: str):
    return await press(client, counter_id, "no-show", entry_id=entry_id)


async def test_the_first_no_show_goes_last_and_the_second_goes_out(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    late, other = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)

    assert await _no_show(client, ids["counter"], late) == (200, "waiting")
    assert await place(client, late) == (1, "waiting", 1)
    seen = (await client.get(f"/public/entries/{late}")).json()
    assert seen["no_show_count"] == 1
    assert await press_next(client, ids["counter"], None) == (200, other)
    assert await press_next(client, ids["counter"], other) == (200, late)

    assert await _no_show(client, ids["counter"], late) == (200, "no_show")
    assert await place(client, late) == (1, "no_show", 0)
    assert await press_next(client, ids["counter"], None) == (200, None)


async def test_only_the_client_at_the_counter_can_be_a_no_show(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    called, waiting = [await join(client, ids["queue"]) for _ in range(2)]
    await press_next(client, ids["counter"], None)

    for entry_id in (waiting, str(uuid.uuid4())):
        assert await _no_show(client, ids["counter"], entry_id) == NOT_HERE
    await _no_show(client, ids["counter"], called)
    # The second tap of a double tap counts nothing.
    assert await _no_show(client, ids["counter"], called) == NOT_HERE
    assert await place(client, called) == (1, "waiting", 1)


async def test_no_show_is_for_the_holder_of_the_counter(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    called = await join(client, ids["queue"])
    await press_next(client, ids["counter"], None)

    await log_in_staff(owner["business_id"])
    refused = await _no_show(client, ids["counter"], called)
    assert refused == (403, "You do not hold this counter")

    await sign_up_owner()
    refused = await _no_show(client, ids["counter"], called)
    assert refused == (404, "Counter not found")

    client.cookies.clear()
    refused = await _no_show(client, ids["counter"], called)
    assert refused == (401, "Not logged in")
    assert await place(client, called) == (1, "called", 0)
