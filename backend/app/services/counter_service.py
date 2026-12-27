"""Who holds which counter."""

import uuid
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    CounterHeld,
    CounterNotHeld,
    CounterTurnedOff,
    NothingToLeave,
    NotLoggedIn,
)
from app.models import Account, Business, Counter
from app.services import business_rows


@dataclass(frozen=True)
class CounterView:
    id: uuid.UUID
    label: str
    is_active: bool
    held_by: Account | None


def view(counter: Counter, holder: Account | None) -> CounterView:
    return CounterView(counter.id, counter.label, counter.is_active, holder)


async def lock_holds(db: AsyncSession, business_id: uuid.UUID) -> None:
    """Call before changing who holds a counter. Lasts until the commit."""
    # One lock per business, so two people swapping counters cannot deadlock.
    # NO KEY UPDATE: rows that point at the business can still be inserted.
    await db.execute(
        select(Business.id)
        .where(Business.id == business_id)
        .with_for_update(key_share=True)
    )


async def free_counters(db: AsyncSession, account_id: uuid.UUID) -> None:
    await db.execute(
        update(Counter).where(Counter.held_by_id == account_id).values(held_by_id=None)
    )


async def hold(
    db: AsyncSession, account: Account, counter_id: uuid.UUID, take_over: bool
) -> CounterView:
    await lock_holds(db, account.business_id)
    # A removal may have committed while this request waited for the lock.
    if not await db.scalar(select(Account.is_active).where(Account.id == account.id)):
        raise NotLoggedIn
    counter = await business_rows.get_counter(db, account.business_id, counter_id)
    if not counter.is_active:
        raise CounterTurnedOff
    if counter.held_by_id != account.id:
        if counter.held_by_id is not None and not take_over:
            holder = await db.get(Account, counter.held_by_id)
            raise CounterHeld(f"{holder.name} holds this counter")
        await free_counters(db, account.id)
        counter.held_by_id = account.id
    await db.commit()
    return view(counter, account)


async def leave(
    db: AsyncSession, account: Account, counter_id: uuid.UUID
) -> CounterView:
    await lock_holds(db, account.business_id)
    counter = await business_rows.get_counter(db, account.business_id, counter_id)
    if counter.held_by_id != account.id:
        raise NothingToLeave
    counter.held_by_id = None
    await db.commit()
    return view(counter, None)


async def require_held(
    db: AsyncSession, account: Account, counter_id: uuid.UUID
) -> Counter:
    """For actions at a counter. Nobody can take it over before the commit."""
    counter = await business_rows.get_counter(db, account.business_id, counter_id)
    await db.refresh(counter, with_for_update=True)
    if counter.held_by_id != account.id:
        raise CounterNotHeld
    return counter
