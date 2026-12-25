import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.queue import QueueResponse
from app.services import queue_session_service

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
