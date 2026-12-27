"""The client now at a counter, for the staff member who holds it."""

from datetime import datetime

from httpx import AsyncClient

from tests.conftest import LogInStaff, SignUpOwner
from tests.room import join, press, press_next, set_up_room


async def _current(client: AsyncClient, counter_id: str) -> tuple[int, dict | None]:
    response = await client.get(f"/counters/{counter_id}/current")
    return response.status_code, response.json()


async def test_the_current_client_stays_until_finished_even_after_the_queue_ended(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await set_up_room(client)
    counter = ids["counter"]
    assert await _current(client, counter) == (200, None)

    amel = await join(client, ids["queue"], "Amel")
    await press_next(client, counter, None)
    await press(client, counter, "no-show", entry_id=amel)
    await press_next(client, counter, None)
    await client.post(f"/queues/{ids['queue']}/end")
    await client.post(f"/services/{ids['service']}/queue")

    status, seen = await _current(client, counter)

    assert status == 200
    assert datetime.fromisoformat(seen.pop("called_at")).tzinfo
    assert seen == {
        "id": amel,
        "ticket_number": 1,
        "status": "called",
        "name": "Amel",
        "no_show_count": 1,
    }
    await press_next(client, counter, amel)
    assert await _current(client, counter) == (200, None)


async def test_only_the_holder_sees_the_current_client(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await set_up_room(client)
    counter = ids["counter"]

    await log_in_staff(owner["business_id"])
    assert await _current(client, counter) == (
        403,
        {"detail": "You do not hold this counter"},
    )
    await sign_up_owner()
    assert await _current(client, counter) == (404, {"detail": "Counter not found"})
    client.cookies.clear()
    assert await _current(client, counter) == (401, {"detail": "Not logged in"})
