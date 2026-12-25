import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.queue import (
    CalledEntryResponse,
    CallRequest,
    EntryResponse,
    JoinRequest,
    PositionResponse,
    QueueResponse,
)
from app.services import queue_service, queue_session_service

router = APIRouter(tags=["queues"])


@router.post(
    "/services/{service_id}/queue", response_model=QueueResponse, status_code=201
)
async def open_queue(
    service_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await queue_session_service.open_queue(
        db, account.business_id, account.id, service_id
    )


@router.get("/services/{service_id}/queue", response_model=QueueResponse)
async def get_live_queue(
    service_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await queue_session_service.get_live_queue(
        db, account.business_id, service_id
    )


@router.post("/queues/{queue_id}/stop", response_model=QueueResponse)
async def stop_queue(
    queue_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await queue_session_service.stop_queue(
        db, account.business_id, account.id, queue_id
    )


@router.post("/queues/{queue_id}/reopen", response_model=QueueResponse)
async def reopen_queue(
    queue_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await queue_session_service.reopen_queue(
        db, account.business_id, account.id, queue_id
    )


@router.post("/queues/{queue_id}/end", response_model=QueueResponse)
async def end_queue(
    queue_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await queue_session_service.end_queue(
        db, account.business_id, account.id, queue_id
    )


@router.post("/queues/{queue_id}/join", response_model=EntryResponse, status_code=201)
async def join_queue(
    queue_id: uuid.UUID, body: JoinRequest, db: AsyncSession = Depends(get_db)
):
    return await queue_service.join_queue(db, queue_id, body.email)


@router.post("/queues/{queue_id}/call-next", response_model=CalledEntryResponse)
async def call_next(
    queue_id: uuid.UUID, body: CallRequest, db: AsyncSession = Depends(get_db)
):
    return await queue_service.call_next(db, queue_id, body.counter_id)


@router.post("/entries/{entry_id}/done", response_model=EntryResponse)
async def mark_done(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await queue_service.mark_done(db, entry_id)


@router.get("/entries/{entry_id}/position", response_model=PositionResponse)
async def get_position(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await queue_service.get_position(db, entry_id)
