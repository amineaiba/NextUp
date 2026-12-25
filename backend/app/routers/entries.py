import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.schemas.entry import EntryResponse, JoinRequest, PlaceResponse
from app.services import entry_service

router = APIRouter(tags=["entries"])


@router.post("/queues/{queue_id}/join", response_model=EntryResponse, status_code=201)
async def join_queue(
    queue_id: uuid.UUID, body: JoinRequest, db: AsyncSession = Depends(get_db)
):
    return await entry_service.join_queue(db, queue_id, body.email)


@router.get("/entries/{entry_id}/position", response_model=PlaceResponse)
async def get_place(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await entry_service.get_place(db, entry_id)
