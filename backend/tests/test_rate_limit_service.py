import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.db import async_session
from app.core.exceptions import TooManyRequests
from app.models import RateLimitHit
from app.services import rate_limit_service

WINDOW = timedelta(minutes=15)


async def _hit(value: str, limit: int = 10) -> uuid.UUID:
    async with async_session() as db:
        return await rate_limit_service.hit(db, "test", value, limit, WINDOW)


async def _rows(value: str) -> int:
    key_hash = security.hash_token(f"test:{value}")
    async with async_session() as db:
        return await db.scalar(
            select(func.count()).where(RateLimitHit.key_hash == key_hash)
        )


async def _age(hit_id: uuid.UUID, age: timedelta) -> None:
    async with async_session() as db:
        await db.execute(
            update(RateLimitHit)
            .where(RateLimitHit.id == hit_id)
            .values(created_at=func.now() - age)
        )
        await db.commit()


async def test_the_limit_is_per_key_and_says_when_to_retry(session: AsyncSession):
    value, other = str(uuid.uuid4()), str(uuid.uuid4())
    first = await _hit(value, limit=2)
    await _hit(value, limit=2)
    await _age(first, timedelta(minutes=10))

    with pytest.raises(TooManyRequests) as refused:
        await _hit(value, limit=2)

    # The oldest hit leaves the window in 5 minutes.
    assert 290 <= int(refused.value.headers["Retry-After"]) <= 300
    await _hit(other, limit=2)


async def test_old_hits_stop_counting_and_are_deleted(session: AsyncSession):
    value = str(uuid.uuid4())
    await _age(await _hit(value, limit=1), WINDOW + timedelta(seconds=1))

    await _hit(value, limit=1)

    assert await _rows(value) == 1


async def test_a_call_also_deletes_old_hits_of_other_keys(session: AsyncSession):
    abandoned = str(uuid.uuid4())
    await _age(await _hit(abandoned), timedelta(days=2))

    await _hit(str(uuid.uuid4()))

    assert await _rows(abandoned) == 0


async def test_twenty_at_once_with_five_tries_left_let_five_pass(
    session: AsyncSession,
):
    value = str(uuid.uuid4())
    for _ in range(5):
        await _hit(value)

    results = await asyncio.gather(
        *(_hit(value) for _ in range(20)), return_exceptions=True
    )

    assert sum(isinstance(r, uuid.UUID) for r in results) == 5
    assert sum(isinstance(r, TooManyRequests) for r in results) == 15
    assert await _rows(value) == 10
