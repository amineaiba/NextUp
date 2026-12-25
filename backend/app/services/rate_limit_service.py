import math
import uuid
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import TooManyRequests
from app.models import RateLimitHit

# No window may be longer than this: older rows of any key are deleted.
RETENTION = timedelta(days=1)
_CLEANUP_BATCH = 100


async def hit(
    db: AsyncSession, action: str, value: str, limit: int, window: timedelta
) -> uuid.UUID:
    """Record one try, or raise TooManyRequests. Commits, so call it first."""
    key_hash = security.hash_token(f"{action}:{value}")
    # Callers of one key take turns, so two of them never both count the same rows.
    await db.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(key_hash, 0)))
    )
    await db.execute(
        delete(RateLimitHit).where(
            RateLimitHit.key_hash == key_hash,
            RateLimitHit.created_at <= func.clock_timestamp() - window,
        )
    )
    await _delete_abandoned(db)

    count, seconds_left = (
        await db.execute(
            select(
                func.count(),
                func.extract(
                    "epoch",
                    func.min(RateLimitHit.created_at) + window - func.clock_timestamp(),
                ),
            ).where(RateLimitHit.key_hash == key_hash)
        )
    ).one()
    if count >= limit:
        await db.commit()
        raise TooManyRequests(retry_after=max(1, math.ceil(seconds_left)))

    hit_id = uuid.uuid4()
    db.add(RateLimitHit(id=hit_id, key_hash=key_hash))
    await db.commit()
    return hit_id


async def forget(db: AsyncSession, *hit_ids: uuid.UUID) -> None:
    # No commit: the caller saves it together with what made the try a good one.
    await db.execute(delete(RateLimitHit).where(RateLimitHit.id.in_(hit_ids)))


async def _delete_abandoned(db: AsyncSession) -> None:
    old = (
        select(RateLimitHit.id)
        .where(RateLimitHit.created_at < func.clock_timestamp() - RETENTION)
        .limit(_CLEANUP_BATCH)
        .with_for_update(skip_locked=True)
    )
    await db.execute(delete(RateLimitHit).where(RateLimitHit.id.in_(old)))
