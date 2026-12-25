import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Counter, Service
from app.services import business_rows, counter_service
from app.services.counter_service import CounterView


async def list_services(db: AsyncSession, business_id: uuid.UUID) -> list[Service]:
    stmt = (
        select(Service)
        .where(Service.business_id == business_id)
        .order_by(Service.name, Service.id)
    )
    return list(await db.scalars(stmt))


async def create_service(
    db: AsyncSession, business_id: uuid.UUID, name: str
) -> Service:
    service = Service(business_id=business_id, name=name)
    db.add(service)
    await db.commit()
    return service


async def rename_service(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID, name: str
) -> Service:
    service = await business_rows.get_service(db, business_id, service_id)
    service.name = name
    await db.commit()
    return service


async def list_counters(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID
) -> list[CounterView]:
    await business_rows.get_service(db, business_id, service_id)
    stmt = (
        select(Counter, Account)
        .outerjoin(Account, Account.id == Counter.held_by_id)
        .where(Counter.service_id == service_id)
        .order_by(Counter.label, Counter.id)
    )
    rows = await db.execute(stmt)
    return [counter_service.view(counter, holder) for counter, holder in rows]


async def create_counter(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID, label: str
) -> CounterView:
    await business_rows.get_service(db, business_id, service_id)
    counter = Counter(service_id=service_id, label=label)
    db.add(counter)
    await db.commit()
    return counter_service.view(counter, None)


async def update_counter(
    db: AsyncSession,
    business_id: uuid.UUID,
    counter_id: uuid.UUID,
    label: str | None,
    is_active: bool | None,
) -> CounterView:
    await counter_service.lock_holds(db, business_id)
    counter = await business_rows.get_counter(db, business_id, counter_id)
    if label is not None:
        counter.label = label
    if is_active is not None:
        counter.is_active = is_active
    if not counter.is_active:
        counter.held_by_id = None
    holder = await db.get(Account, counter.held_by_id) if counter.held_by_id else None
    await db.commit()
    return counter_service.view(counter, holder)
