import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.calling import CallRequest, EntryRequest, NextRequest
from app.schemas.entry import CurrentClient, StaffEntryResponse
from app.services import called_client_service, calling_service

router = APIRouter(prefix="/counters", tags=["calling"])


@router.get("/{counter_id}/current", response_model=CurrentClient | None)
async def get_current(
    counter_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await calling_service.get_current(db, account, counter_id)


@router.post("/{counter_id}/next", response_model=StaffEntryResponse | None)
async def call_next(
    counter_id: uuid.UUID,
    body: NextRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await calling_service.call_next(db, account, counter_id, body.finishes)


@router.post("/{counter_id}/call", response_model=StaffEntryResponse | None)
async def call_client(
    counter_id: uuid.UUID,
    body: CallRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await calling_service.call_client(
        db, account, counter_id, body.entry_id, body.finishes
    )


@router.post("/{counter_id}/no-show", response_model=StaffEntryResponse)
async def mark_no_show(
    counter_id: uuid.UUID,
    body: EntryRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await called_client_service.mark_no_show(
        db, account, counter_id, body.entry_id
    )


@router.post("/{counter_id}/put-back", response_model=StaffEntryResponse)
async def put_back(
    counter_id: uuid.UUID,
    body: EntryRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await called_client_service.put_back(db, account, counter_id, body.entry_id)
