"""A service at work: staff, a held counter, an open queue, waiting clients."""

import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Queue, Service
from app.models.enums import AccountRole


async def add_staff(session: AsyncSession, queue: Queue, count: int) -> list[Account]:
    service = await session.get(Service, queue.service_id)
    accounts = [
        Account(
            business_id=service.business_id,
            name=f"Staff {number}",
            email=f"{uuid.uuid4()}@test.dev",
            password_hash="unused",
            role=AccountRole.STAFF,
        )
        for number in range(count)
    ]
    session.add_all(accounts)
    await session.commit()
    return accounts


async def set_up_room(client: AsyncClient) -> dict[str, str]:
    """An open queue and a counter held by the logged-in owner."""
    service = (await client.post("/services", json={"name": "Consultation"})).json()
    url = f"/services/{service['id']}"
    counter = await client.post(f"{url}/counters", json={"label": "Room 1"})
    queue = await client.post(f"{url}/queue")
    ids = {
        "service": service["id"],
        "counter": counter.json()["id"],
        "queue": queue.json()["id"],
    }
    held = await client.post(
        f"/counters/{ids['counter']}/hold", json={"take_over": False}
    )
    assert held.status_code == 200, held.text
    return ids


async def join(client: AsyncClient, queue_id: str, name: str = "Lina") -> str:
    # Without its phone cookie the client is a new phone, so it gets a new entry.
    client.cookies.delete("phone")
    response = await client.post(f"/public/queues/{queue_id}/join", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def press(
    client: AsyncClient, counter_id: str, action: str, **body: str | None
) -> tuple[int, str | None]:
    """The status code, then the entry's new state or the error."""
    response = await client.post(f"/counters/{counter_id}/{action}", json=body)
    answer = response.json()
    return response.status_code, answer.get("status", answer.get("detail"))


async def press_next(
    client: AsyncClient, counter_id: str, finishes: str | None
) -> tuple[int, str | None]:
    """The status code, then the entry now at the counter or the error."""
    response = await client.post(
        f"/counters/{counter_id}/next", json={"finishes": finishes}
    )
    body = response.json()
    return response.status_code, body and body.get("id", body.get("detail"))


async def entry_state(client: AsyncClient, entry_id: str) -> str:
    return (await client.get(f"/public/entries/{entry_id}")).json()["status"]


async def place(client: AsyncClient, entry_id: str) -> tuple[int, str, int]:
    """The ticket number, the state and the people ahead, as the client sees them."""
    seen = (await client.get(f"/public/entries/{entry_id}")).json()
    return seen["ticket_number"], seen["status"], seen["people_ahead"]
