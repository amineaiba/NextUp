import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import BadCredentials
from app.models import Account, LoginSession
from app.services import rate_limit_service

SESSION_LIFETIME = timedelta(days=30)
EMAIL_FAILURES = 10
ADDRESS_FAILURES = 100
FAILURE_WINDOW = timedelta(minutes=15)
# Checked when the email is unknown, so that answer takes as long as the others.
_NO_ACCOUNT_HASH = security.hash_password(security.create_token())


def start_session(db: AsyncSession, account_id: uuid.UUID) -> str:
    # No commit: sign-up saves the session together with the new account.
    token = security.create_token()
    db.add(
        LoginSession(
            token_hash=security.hash_token(token),
            account_id=account_id,
            expires_at=func.now() + SESSION_LIFETIME,
        )
    )
    return token


async def log_in(
    db: AsyncSession, email: str, password: str, address: str
) -> tuple[Account, str]:
    # Counted before the check and taken back on success: counting only after a
    # failure would let many guesses sent at once all pass.
    hits = [
        await rate_limit_service.hit(
            db,
            "login",
            f"{address} {email.lower()}",
            EMAIL_FAILURES,
            FAILURE_WINDOW,
        ),
        await rate_limit_service.hit(
            db, "login-address", address, ADDRESS_FAILURES, FAILURE_WINDOW
        ),
    ]
    stmt = select(Account).where(Account.email == email.lower())
    account = (await db.execute(stmt)).scalar_one_or_none()
    # Gives the pooled connection back while the slow hash runs.
    await db.commit()

    password_hash = account.password_hash if account else _NO_ACCOUNT_HASH
    matches = await asyncio.to_thread(security.check_password, password, password_hash)
    if account is None or not matches or not account.is_active:
        raise BadCredentials

    await db.execute(
        delete(LoginSession).where(
            LoginSession.account_id == account.id,
            LoginSession.expires_at <= func.now(),
        )
    )
    await rate_limit_service.forget(db, *hits)
    token = start_session(db, account.id)
    await db.commit()
    return account, token


async def log_out(db: AsyncSession, token: str) -> None:
    await db.execute(
        delete(LoginSession).where(
            LoginSession.token_hash == security.hash_token(token)
        )
    )
    await db.commit()


async def find_account(db: AsyncSession, token: str) -> Account | None:
    stmt = (
        select(Account)
        .join(LoginSession, LoginSession.account_id == Account.id)
        .where(
            LoginSession.token_hash == security.hash_token(token),
            LoginSession.expires_at > func.now(),
            Account.is_active,
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()
