from fastapi import Cookie, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.exceptions import NotLoggedIn, OwnerOnly
from app.models import Account
from app.models.enums import AccountRole
from app.services import session_service

SESSION_COOKIE = "session"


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
