import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.entry import BoardEntry, JoinRequest, StaffEntryResponse
from app.services import board_service, joining_service, leaving_service

# What staff do with a queue's entries.
router = APIRouter(tags=["entries"])


@router.get("/queues/{queue_id}/entries", response_model=list[BoardEntry])
async def get_board(
    queue_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await board_service.get_board(db, account.business_id, queue_id)


@router.post(
    "/queues/{queue_id}/entries", response_model=StaffEntryResponse, status_code=201
)
async def add_entry(
    queue_id: uuid.UUID,
    body: JoinRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await joining_service.add_entry(db, account, queue_id, body.name)


@router.post("/entries/{entry_id}/remove", response_model=StaffEntryResponse)
async def remove_entry(
    entry_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await leaving_service.remove_entry(db, account, entry_id)
