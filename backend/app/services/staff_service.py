import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import InviteNotFound, OwnerNotRemovable, StaffNotFound
from app.models import Account, Invite, LoginSession
from app.models.enums import AccountRole
from app.services import (
    account_service,
    counter_service,
    rate_limit_service,
    session_service,
)

INVITE_LIFETIME = timedelta(days=7)
ACCEPT_LIMIT = 10
ACCEPT_WINDOW = timedelta(hours=1)


async def create_invite(db: AsyncSession, business_id: uuid.UUID) -> str:
    token = security.create_token()
    db.add(
        Invite(
            business_id=business_id,
            token_hash=security.hash_token(token),
            expires_at=func.now() + INVITE_LIFETIME,
        )
    )
    await db.commit()
    return token


async def accept_invite(
    db: AsyncSession,
    token: str,
    name: str,
    email: str,
    password: str,
    address: str,
) -> tuple[Account, str]:
    """Use up the invite, create the staff account and log it in."""
    await rate_limit_service.hit(
        db, "accept-invite", address, ACCEPT_LIMIT, ACCEPT_WINDOW
    )
    password_hash = await asyncio.to_thread(security.hash_password, password)

    # One statement, so two people can never use the same invite.
    business_id = await db.scalar(
        update(Invite)
        .where(
            Invite.token_hash == security.hash_token(token),
            Invite.used_at.is_(None),
            Invite.expires_at > func.now(),
        )
        .values(used_at=func.now())
        .returning(Invite.business_id)
    )
    if business_id is None:
        raise InviteNotFound

    account = await account_service.add_account(
        db, business_id, name, email, password_hash, AccountRole.STAFF
    )
    session_token = session_service.start_session(db, account.id)
    await db.commit()
    return account, session_token


async def list_staff(db: AsyncSession, business_id: uuid.UUID) -> list[Account]:
    stmt = (
        select(Account)
        .where(
            Account.business_id == business_id,
            Account.role == AccountRole.STAFF,
            Account.is_active,
        )
        .order_by(Account.name, Account.id)
    )
    return list(await db.scalars(stmt))


async def remove_staff(
    db: AsyncSession, business_id: uuid.UUID, account_id: uuid.UUID
) -> None:
    await counter_service.lock_holds(db, business_id)
    stmt = select(Account).where(
        Account.id == account_id, Account.business_id == business_id
    )
    account = await db.scalar(stmt)
    if account is None:
        raise StaffNotFound
    if account.role == AccountRole.OWNER:
        raise OwnerNotRemovable
    # The row stays: the event log points at it.
    account.is_active = False
    await counter_service.free_counters(db, account.id)
    await db.execute(delete(LoginSession).where(LoginSession.account_id == account.id))
    await db.commit()
