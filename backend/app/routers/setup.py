import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account, current_owner
from app.schemas.setup import (
    CounterChanges,
    CounterRequest,
    CounterResponse,
    ServiceRequest,
    ServiceResponse,
)
from app.services import setup_service

router = APIRouter(tags=["setup"])


@router.get("/services", response_model=list[ServiceResponse])
async def list_services(
    account: Account = Depends(current_account), db: AsyncSession = Depends(get_db)
):
    return await setup_service.list_services(db, account.business_id)


@router.post("/services", response_model=ServiceResponse, status_code=201)
async def create_service(
    body: ServiceRequest,
    account: Account = Depends(current_owner),
    db: AsyncSession = Depends(get_db),
):
    return await setup_service.create_service(db, account.business_id, body.name)


@router.patch("/services/{service_id}", response_model=ServiceResponse)
async def rename_service(
    service_id: uuid.UUID,
    body: ServiceRequest,
    account: Account = Depends(current_owner),
    db: AsyncSession = Depends(get_db),
):
    return await setup_service.rename_service(
        db, account.business_id, service_id, body.name
    )


@router.get("/services/{service_id}/counters", response_model=list[CounterResponse])
async def list_counters(
    service_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await setup_service.list_counters(db, account.business_id, service_id)


@router.post(
    "/services/{service_id}/counters",
    response_model=CounterResponse,
    status_code=201,
)
async def create_counter(
    service_id: uuid.UUID,
    body: CounterRequest,
    account: Account = Depends(current_owner),
    db: AsyncSession = Depends(get_db),
):
    return await setup_service.create_counter(
        db, account.business_id, service_id, body.label
    )


@router.patch("/counters/{counter_id}", response_model=CounterResponse)
async def update_counter(
    counter_id: uuid.UUID,
    body: CounterChanges,
    account: Account = Depends(current_owner),
    db: AsyncSession = Depends(get_db),
):
    return await setup_service.update_counter(
        db, account.business_id, counter_id, body.label, body.is_active
    )
