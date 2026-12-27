import uuid

from fastapi import APIRouter, Cookie, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.db import get_db
from app.routers.deps import PHONE_COOKIE, client_address, set_phone_cookie
from app.schemas.business_page import BusinessPage
from app.schemas.display import Display
from app.schemas.entry import EntryResponse, JoinRequest, PlaceResponse
from app.services import (
    business_page_service,
    display_service,
    joining_service,
    leaving_service,
    place_service,
)

# No login: an unguessable ID is what gives access.
router = APIRouter(prefix="/public", tags=["public"])


@router.get("/businesses/{business_id}", response_model=BusinessPage)
async def get_business_page(
    business_id: uuid.UUID,
    response: Response,
    phone: str | None = Cookie(None, alias=PHONE_COOKIE),
    db: AsyncSession = Depends(get_db),
):
    page = await business_page_service.get_page(db, business_id)
    # Before the first join, so a double tap on it already comes from one phone.
    if not phone:
        set_phone_cookie(response, security.create_token())
    return page


@router.get("/businesses/{business_id}/display", response_model=Display)
async def get_display(business_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await display_service.get_display(db, business_id)


@router.post("/queues/{queue_id}/join", response_model=EntryResponse, status_code=201)
async def join_queue(
    queue_id: uuid.UUID,
    body: JoinRequest,
    response: Response,
    phone: str | None = Cookie(None, alias=PHONE_COOKIE),
    address: str = Depends(client_address),
    db: AsyncSession = Depends(get_db),
):
    token = phone or security.create_token()
    entry, created = await joining_service.join_queue(
        db, queue_id, body.name, token, address
    )
    if not created:
        response.status_code = 200
    if token != phone:
        set_phone_cookie(response, token)
    return entry


@router.get("/entries/{entry_id}", response_model=PlaceResponse)
async def get_place(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await place_service.get_place(db, entry_id)


@router.post("/entries/{entry_id}/leave", response_model=EntryResponse)
async def leave_queue(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await leaving_service.leave_queue(db, entry_id)
