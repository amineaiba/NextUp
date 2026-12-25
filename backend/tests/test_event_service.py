import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session
from app.core.exceptions import (
    AlreadyInQueue,
    CounterNotFound,
    EntryNotCallable,
    NoOneWaiting,
)
from app.models import Account, Queue, QueueEntry, QueueEvent, Service
from app.models.enums import AccountRole, QueueEventType
from app.services import event_service, queue_service


async def _events(queue_id: uuid.UUID) -> list[tuple]:
    stmt = (
        select(QueueEvent.event_type, QueueEvent.queue_entry_id, QueueEvent.counter_id)
        .where(QueueEvent.queue_id == queue_id)
        .order_by(QueueEvent.created_at)
    )
    # A new session sees only committed rows, like the next request would.
    async with async_session() as db:
        return [tuple(row) for row in await db.execute(stmt)]


async def test_join_writes_a_joined_event(
    session: AsyncSession, open_queue: Queue, unique_email: str
):
    entry = await queue_service.join_queue(session, open_queue.id, unique_email)

    assert await _events(open_queue.id) == [(QueueEventType.JOINED, entry.id, None)]


async def test_call_next_writes_a_called_event(
    session: AsyncSession,
    open_queue: Queue,
    counter_id: uuid.UUID,
    unique_email: str,
):
    entry = await queue_service.join_queue(session, open_queue.id, unique_email)

    await queue_service.call_next(session, open_queue.id, counter_id)

    assert (await _events(open_queue.id))[1:] == [
        (QueueEventType.CALLED, entry.id, counter_id)
    ]


async def test_mark_done_writes_a_done_event(
    session: AsyncSession,
    open_queue: Queue,
    counter_id: uuid.UUID,
    unique_email: str,
):
    entry = await queue_service.join_queue(session, open_queue.id, unique_email)
    await queue_service.call_next(session, open_queue.id, counter_id)

    await queue_service.mark_done(session, entry.id)

    assert (await _events(open_queue.id))[2:] == [
        (QueueEventType.DONE, entry.id, counter_id)
    ]


async def test_duplicate_join_writes_no_event(
    session: AsyncSession, open_queue: Queue, unique_email: str
):
    # Read once: the rollback inside join_queue expires open_queue.
    queue_id = open_queue.id
    entry = await queue_service.join_queue(session, queue_id, unique_email)
    entry_id = entry.id

    with pytest.raises(AlreadyInQueue):
        await queue_service.join_queue(session, queue_id, unique_email)

    assert await _events(queue_id) == [(QueueEventType.JOINED, entry_id, None)]


async def test_call_next_on_empty_queue_writes_no_event(
    session: AsyncSession, open_queue: Queue, counter_id: uuid.UUID
):
    with pytest.raises(NoOneWaiting):
        await queue_service.call_next(session, open_queue.id, counter_id)

    assert await _events(open_queue.id) == []


async def test_call_next_with_wrong_counter_writes_no_event(
    session: AsyncSession, open_queue: Queue, unique_email: str
):
    entry = await queue_service.join_queue(session, open_queue.id, unique_email)

    with pytest.raises(CounterNotFound):
        await queue_service.call_next(session, open_queue.id, uuid.uuid4())

    assert await _events(open_queue.id) == [(QueueEventType.JOINED, entry.id, None)]


async def test_mark_done_in_wrong_state_writes_no_event(
    session: AsyncSession, open_queue: Queue, unique_email: str
):
    entry = await queue_service.join_queue(session, open_queue.id, unique_email)

    with pytest.raises(EntryNotCallable):
        await queue_service.mark_done(session, entry.id)

    assert await _events(open_queue.id) == [(QueueEventType.JOINED, entry.id, None)]


async def test_failing_event_is_not_a_duplicate_join_and_saves_nothing(
    session: AsyncSession,
    open_queue: Queue,
    unique_email: str,
    monkeypatch: pytest.MonkeyPatch,
):
    queue_id = open_queue.id
    add_event = event_service.add_event

    def add_broken_event(db, event_type, _queue_id, entry_id):
        add_event(db, event_type, uuid.uuid4(), entry_id)

    monkeypatch.setattr(event_service, "add_event", add_broken_event)

    with pytest.raises(IntegrityError):
        await queue_service.join_queue(session, queue_id, unique_email)

    await session.rollback()
    entries = select(QueueEntry.id).where(QueueEntry.queue_id == queue_id)
    assert (await session.execute(entries)).all() == []


async def test_database_accepts_every_event_type(
    session: AsyncSession, open_queue: Queue
):
    for event_type in QueueEventType:
        event_service.add_event(session, event_type, open_queue.id)

    await session.commit()

    assert len(await _events(open_queue.id)) == 13


async def test_event_outlives_the_account_that_made_it(
    session: AsyncSession, open_queue: Queue, unique_email: str
):
    service = await session.get(Service, open_queue.service_id)
    account = Account(
        business_id=service.business_id,
        name="Sam",
        email=unique_email,
        password_hash="unused",
        role=AccountRole.STAFF,
    )
    session.add(account)
    await session.commit()
    saved_account = select(QueueEvent.account_id).where(
        QueueEvent.queue_id == open_queue.id
    )

    event_service.add_event(
        session, QueueEventType.QUEUE_OPENED, open_queue.id, account_id=account.id
    )
    await session.commit()
    assert await session.scalar(saved_account) == account.id

    await session.delete(account)
    await session.commit()
    async with async_session() as db:
        assert (await db.execute(saved_account)).all() == [(None,)]
