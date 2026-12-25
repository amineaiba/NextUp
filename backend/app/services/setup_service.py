import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Counter, Service
from app.services import business_rows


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
) -> list[Counter]:
    await business_rows.get_service(db, business_id, service_id)
    stmt = (
        select(Counter)
        .where(Counter.service_id == service_id)
        .order_by(Counter.label, Counter.id)
    )
    return list(await db.scalars(stmt))


async def create_counter(
    db: AsyncSession, business_id: uuid.UUID, service_id: uuid.UUID, label: str
) -> Counter:
    await business_rows.get_service(db, business_id, service_id)
    counter = Counter(service_id=service_id, label=label)
    db.add(counter)
    await db.commit()
    return counter


async def update_counter(
    db: AsyncSession,
    business_id: uuid.UUID,
    counter_id: uuid.UUID,
    label: str | None,
    is_active: bool | None,
) -> Counter:
    counter = await business_rows.get_counter(db, business_id, counter_id)
    if label is not None:
        counter.label = label
    if is_active is not None:
        counter.is_active = is_active
    await db.commit()
    return counter
