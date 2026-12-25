import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core import security
from app.core.db import async_session, engine
from app.main import app
from app.models import Account, Business, Counter, Queue, Service
from app.models.enums import AccountRole, QueueStatus

SignUpOwner = Callable[..., Awaitable[dict[str, str]]]
LogInStaff = Callable[[str], Awaitable[None]]


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    """One session per test, matching how a request gets its own session."""
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        yield db
    # Each test runs in its own event loop, and an asyncpg connection only
    # works on the loop that opened it. Drop the pool here, or the next test
    # gets handed a connection from a loop that no longer exists.
    await engine.dispose()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """HTTP client on the real app. Deletes the businesses it signed up."""
    business_ids: list[str] = []

    async def remember_business(response: Response) -> None:
        if response.url.path == "/auth/signup" and response.status_code == 201:
            await response.aread()
            business_ids.append(response.json()["business_id"])

    # https: the client only sends a Secure cookie back over https.
    async with AsyncClient(
        # Its own address: rate limits are saved, so tests must not share one.
        transport=ASGITransport(app=app, client=(str(uuid.uuid4()), 123)),
        base_url="https://testserver",
        event_hooks={"response": [remember_business]},
    ) as http:
        yield http

    async with async_session() as db:
        # Queues first: queue_entries.counter_id has no ON DELETE rule.
        services = select(Service.id).where(Service.business_id.in_(business_ids))
        await db.execute(delete(Queue).where(Queue.service_id.in_(services)))
        await db.execute(delete(Business).where(Business.id.in_(business_ids)))
        await db.commit()
    await engine.dispose()


@pytest.fixture
def sign_up_owner(client: AsyncClient) -> SignUpOwner:
    """Sign up a new owner and leave the client logged in as them.

    Returns the account fields plus the password. Keyword arguments replace
    fields of the request.
    """

    async def sign_up(**changes: str) -> dict[str, str]:
        body = {
            "business_name": "Test Clinic",
            "name": "Sam Owner",
            "email": f"{uuid.uuid4()}@test.dev",
            "password": "correct horse",
            **changes,
        }
        response = await client.post("/auth/signup", json=body)
        assert response.status_code == 201, response.text
        return {"password": body["password"], **response.json()}

    return sign_up


@pytest.fixture
def log_in_staff(client: AsyncClient) -> LogInStaff:
    """Add a staff account to a business and leave the client logged in as them."""

    async def log_in(business_id: str) -> None:
        email, password = f"{uuid.uuid4()}@test.dev", "correct horse"
        async with async_session() as db:
            db.add(
                Account(
                    business_id=uuid.UUID(business_id),
                    name="Nadia Staff",
                    email=email,
                    password_hash=security.hash_password(password),
                    role=AccountRole.STAFF,
                )
            )
            await db.commit()
        response = await client.post(
            "/auth/login", json={"email": email, "password": password}
        )
        assert response.status_code == 200, response.text

    return log_in


@pytest_asyncio.fixture
async def open_queue(session: AsyncSession) -> AsyncGenerator[Queue, None]:
    """A business -> service -> open queue, torn down after the test.

    Own UUIDs, not the dev_seed.sql ones: tests never touch seed data. No
    relationship() on the models (deliberate, see queue_service.py), so the
    foreign keys are set by hand instead of by assigning related objects.
    """
    business_id = uuid.uuid4()
    service_id = uuid.uuid4()
    queue_id = uuid.uuid4()

    # No relationship() on the models, so the session does not know these rows
    # depend on each other. Commit in FK order by hand instead of one add_all.
    session.add(Business(id=business_id, name="Test Clinic"))
    await session.commit()

    session.add(Service(id=service_id, name="General Checkup", business_id=business_id))
    await session.commit()

    queue = Queue(id=queue_id, status=QueueStatus.OPEN, service_id=service_id)
    session.add(queue)
    session.add(Counter(label="Counter A", service_id=service_id))
    await session.commit()
    await session.refresh(queue)

    yield queue

    # queue_entries.counter_id has no ON DELETE rule, so entries must be gone
    # before the counters are. Deleting the queue cascades to its entries;
    # the business then cascades to service, counter, and the empty queue
    # (the CASCADE rules live in the migrations, not in the ORM).
    await session.delete(queue)
    await session.commit()
    business = await session.get(Business, business_id)
    await session.delete(business)
    await session.commit()


@pytest_asyncio.fixture
async def counter_id(session: AsyncSession, open_queue: Queue) -> uuid.UUID:
    """The one counter open_queue created, for tests that need to call_next."""
    return (
        await session.execute(
            select(Counter.id).where(Counter.service_id == open_queue.service_id)
        )
    ).scalar_one()


@pytest.fixture
def unique_email() -> str:
    return f"{uuid.uuid4()}@test.dev"
