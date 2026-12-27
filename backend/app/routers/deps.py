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
PHONE_COOKIE = "phone"
_PHONE_MAX_AGE = 365 * 24 * 60 * 60


def _set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def set_session_cookie(response: Response, token: str, max_age: int = _MAX_AGE) -> None:
    _set_cookie(response, SESSION_COOKIE, token, max_age)


def set_phone_cookie(response: Response, token: str) -> None:
    _set_cookie(response, PHONE_COOKIE, token, _PHONE_MAX_AGE)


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
