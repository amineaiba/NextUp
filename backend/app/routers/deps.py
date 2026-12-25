from fastapi import Cookie, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.exceptions import NotLoggedIn, OwnerOnly
from app.models import Account
from app.models.enums import AccountRole
from app.services import session_service

SESSION_COOKIE = "session"
_MAX_AGE = int(session_service.SESSION_LIFETIME.total_seconds())


def set_session_cookie(response: Response, token: str, max_age: int = _MAX_AGE) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def client_address(request: Request) -> str:
    return request.client.host if request.client else ""


async def current_account(
    token: str | None = Cookie(None, alias=SESSION_COOKIE),
    db: AsyncSession = Depends(get_db),
) -> Account:
    account = await session_service.find_account(db, token) if token else None
    if account is None:
        raise NotLoggedIn
    return account


async def current_owner(account: Account = Depends(current_account)) -> Account:
    if account.role != AccountRole.OWNER:
        raise OwnerOnly
    return account
