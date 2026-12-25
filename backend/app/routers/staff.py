import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import client_address, current_owner, set_session_cookie
from app.schemas.auth import AccountResponse
from app.schemas.staff import AcceptInviteRequest, InviteResponse
from app.services import staff_service

router = APIRouter(prefix="/staff", tags=["staff"])


@router.post("/invites", response_model=InviteResponse, status_code=201)
async def create_invite(
    account: Account = Depends(current_owner), db: AsyncSession = Depends(get_db)
):
    return {"token": await staff_service.create_invite(db, account.business_id)}


@router.post("/invites/accept", response_model=AccountResponse, status_code=201)
async def accept_invite(
    body: AcceptInviteRequest,
    response: Response,
    address: str = Depends(client_address),
    db: AsyncSession = Depends(get_db),
):
    account, token = await staff_service.accept_invite(
        db, body.token, body.name, body.email, body.password, address
    )
    set_session_cookie(response, token)
    return account


@router.get("", response_model=list[AccountResponse])
async def list_staff(
    account: Account = Depends(current_owner), db: AsyncSession = Depends(get_db)
):
    return await staff_service.list_staff(db, account.business_id)


@router.delete("/{account_id}", status_code=204)
async def remove_staff(
    account_id: uuid.UUID,
    account: Account = Depends(current_owner),
    db: AsyncSession = Depends(get_db),
) -> None:
    await staff_service.remove_staff(db, account.business_id, account_id)
