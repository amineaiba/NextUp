from fastapi import APIRouter, Cookie, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import Account
from app.routers.deps import (
    SESSION_COOKIE,
    client_address,
    current_account,
    set_session_cookie,
)
from app.schemas.auth import AccountResponse, LoginRequest, SignupRequest
from app.services import account_service, session_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AccountResponse, status_code=201)
async def sign_up(
    body: SignupRequest,
    response: Response,
    address: str = Depends(client_address),
    db: AsyncSession = Depends(get_db),
):
    account, token = await account_service.sign_up(
        db, body.business_name, body.name, body.email, body.password, address
    )
    set_session_cookie(response, token)
    return account


@router.post("/login", response_model=AccountResponse)
async def log_in(
    body: LoginRequest,
    response: Response,
    address: str = Depends(client_address),
    db: AsyncSession = Depends(get_db),
):
    account, token = await session_service.log_in(
        db, body.email, body.password, address
    )
    set_session_cookie(response, token)
    return account


@router.post("/logout", status_code=204)
async def log_out(
    response: Response,
    token: str | None = Cookie(None, alias=SESSION_COOKIE),
    db: AsyncSession = Depends(get_db),
) -> None:
    # No login check: logging out twice, or with a dead cookie, is not an error.
    if token:
        await session_service.log_out(db, token)
    set_session_cookie(response, "", max_age=0)


@router.get("/me", response_model=AccountResponse)
async def me(account: Account = Depends(current_account)):
    return account
