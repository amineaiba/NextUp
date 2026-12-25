import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.counter import HoldRequest
from app.schemas.setup import CounterResponse
from app.services import counter_service

router = APIRouter(prefix="/counters", tags=["counters"])


@router.post("/{counter_id}/hold", response_model=CounterResponse)
async def hold_counter(
    counter_id: uuid.UUID,
    body: HoldRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await counter_service.hold(db, account, counter_id, body.take_over)


@router.post("/{counter_id}/leave", response_model=CounterResponse)
async def leave_counter(
    counter_id: uuid.UUID,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await counter_service.leave(db, account, counter_id)
