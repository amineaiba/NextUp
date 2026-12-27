"""Who may open, read and change a queue, and what the log says about it."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.db import async_session
from app.models import QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import LogInStaff, SignUpOwner

ENDPOINTS = [
    ("POST", "/services/{service}/queue", "Service not found"),
    ("GET", "/services/{service}/queue", "Service not found"),
    ("POST", "/queues/{queue}/stop", "Queue not found"),
    ("POST", "/queues/{queue}/reopen", "Queue not found"),
    ("POST", "/queues/{queue}/end", "Queue not found"),
]


async def _open_queue(client: AsyncClient) -> dict[str, str]:
    service = (await client.post("/services", json={"name": "Consultation"})).json()
    queue = (await client.post(f"/services/{service['id']}/queue")).json()
    return {"service": service["id"], "queue": queue["id"]}


@pytest.mark.parametrize(("method", "path", "missing"), ENDPOINTS)
async def test_ids_of_another_business_are_not_found(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    method: str,
    path: str,
    missing: str,
):
    await sign_up_owner()
    theirs = await _open_queue(client)
    await sign_up_owner()

    response = await client.request(method, path.format(**theirs))

    assert (response.status_code, response.json()) == (404, {"detail": missing})


@pytest.mark.parametrize(("method", "path", "missing"), ENDPOINTS)
async def test_every_queue_endpoint_needs_a_login(
    client: AsyncClient, method: str, path: str, missing: str
):
    url = path.format(service=uuid.uuid4(), queue=uuid.uuid4())

    response = await client.request(method, url)

    assert (response.status_code, response.json()) == (401, {"detail": "Not logged in"})


async def test_each_change_is_logged_with_the_account(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    ids = await _open_queue(client)
    await client.post(f"/queues/{ids['queue']}/stop")
    await log_in_staff(owner["business_id"])
    staff = (await client.get("/auth/me")).json()
    await client.post(f"/queues/{ids['queue']}/reopen")
    await client.post(f"/queues/{ids['queue']}/end")
    # A refused change leaves no event.
    await client.post(f"/queues/{ids['queue']}/end")

    stmt = (
        select(QueueEvent.event_type, QueueEvent.account_id)
        .where(QueueEvent.queue_id == uuid.UUID(ids["queue"]))
        .order_by(QueueEvent.created_at)
    )
    async with async_session() as db:
        events = [tuple(row) for row in await db.execute(stmt)]
    owner_id, staff_id = uuid.UUID(owner["id"]), uuid.UUID(staff["id"])
    assert events == [
        (QueueEventType.QUEUE_OPENED, owner_id),
        (QueueEventType.QUEUE_STOPPED, owner_id),
        (QueueEventType.QUEUE_REOPENED, staff_id),
        (QueueEventType.QUEUE_ENDED, staff_id),
    ]
