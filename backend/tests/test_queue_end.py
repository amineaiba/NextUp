"""An ended queue, by hand or by age: what every read and action answers."""

import uuid
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.core.db import async_session
from app.models import Queue, QueueEvent
from app.models.enums import QueueEventType
from tests.conftest import SignUpOwner
from tests.room import join, press_next, set_up_room

WRONG_STATE = "The queue is not in a state that allows this"


async def _age(queue_id: str, age: timedelta) -> None:
    async with async_session() as db:
        await db.execute(
            update(Queue)
            .where(Queue.id == uuid.UUID(queue_id))
            .values(opened_at=func.now() - age)
        )
        await db.commit()


async def _busy_queue(client: AsyncClient) -> dict[str, str]:
    """An open queue with one client called and one still waiting."""
    ids = await set_up_room(client)
    called, waiting = [await join(client, ids["queue"]) for _ in range(2)]
    assert await press_next(client, ids["counter"], None) == (200, called)
    return {**ids, "called": called, "waiting": waiting}


async def _queue_state(client: AsyncClient, entry_id: str) -> str:
    return (await client.get(f"/public/entries/{entry_id}")).json()["queue_status"]


async def test_the_position_answer_follows_the_queue_state(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await _busy_queue(client)
    assert await _queue_state(client, ids["waiting"]) == "open"

    await client.post(f"/queues/{ids['queue']}/stop")
    assert await _queue_state(client, ids["waiting"]) == "stopped"

    await client.post(f"/queues/{ids['queue']}/end")
    assert await _queue_state(client, ids["waiting"]) == "ended"


@pytest.mark.parametrize("stopped", [False, True], ids=["open", "stopped"])
async def test_a_queue_older_than_24_hours_is_ended_everywhere(
    client: AsyncClient, sign_up_owner: SignUpOwner, stopped: bool
):
    await sign_up_owner()
    ids = await _busy_queue(client)
    if stopped:
        await client.post(f"/queues/{ids['queue']}/stop")
    await _age(ids["queue"], timedelta(hours=24, minutes=1))

    assert await _queue_state(client, ids["waiting"]) == "ended"
    live = await client.get(f"/services/{ids['service']}/queue")
    assert live.status_code == 404
    client.cookies.delete("phone")
    joined = await client.post(
        f"/public/queues/{ids['queue']}/join", json={"name": "Late"}
    )
    assert joined.status_code == 404
    for action in ("stop", "reopen", "end"):
        response = await client.post(f"/queues/{ids['queue']}/{action}")
        assert response.json() == {"detail": WRONG_STATE}, action
    # The client at the counter is finished, but nobody new is called.
    assert await press_next(client, ids["counter"], ids["called"]) == (200, None)
    assert (await press_next(client, ids["counter"], None))[0] == 409


async def test_a_queue_just_under_24_hours_old_still_works(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await _busy_queue(client)
    await _age(ids["queue"], timedelta(hours=23, minutes=59))

    assert await _queue_state(client, ids["waiting"]) == "open"
    assert (await client.post(f"/queues/{ids['queue']}/stop")).status_code == 200
    assert await press_next(client, ids["counter"], ids["called"]) == (
        200,
        ids["waiting"],
    )


async def test_opening_after_an_expired_queue_records_that_it_ended(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    ids = await _busy_queue(client)
    await _age(ids["queue"], timedelta(hours=25))

    opened = await client.post(f"/services/{ids['service']}/queue")

    assert opened.status_code == 201, opened.text
    ended = select(QueueEvent.account_id).where(
        QueueEvent.queue_id == uuid.UUID(ids["queue"]),
        QueueEvent.event_type == QueueEventType.QUEUE_ENDED,
    )
    async with async_session() as db:
        assert (await db.execute(ended)).all() == [(None,)]
    client.cookies.delete("phone")
    joined = await client.post(
        f"/public/queues/{opened.json()['id']}/join", json={"name": "First"}
    )
    assert joined.json()["ticket_number"] == 1
