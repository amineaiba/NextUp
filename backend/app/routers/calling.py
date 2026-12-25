import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import current_account
from app.schemas.calling import CalledEntryResponse, NextRequest
from app.services import calling_service

router = APIRouter(prefix="/counters", tags=["calling"])


@router.post("/{counter_id}/next", response_model=CalledEntryResponse | None)
async def call_next(
    counter_id: uuid.UUID,
    body: NextRequest,
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
):
    return await calling_service.call_next(db, account, counter_id, body.finishes)
