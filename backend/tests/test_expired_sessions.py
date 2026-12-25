import uuid
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.db import async_session
from app.models import LoginSession
from tests.conftest import SignUpOwner


async def test_login_deletes_the_expired_sessions_of_that_account(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    other = await sign_up_owner()
    account = await sign_up_owner()
    accounts = [uuid.UUID(a["id"]) for a in (account, other)]
    past = datetime.now(UTC) - timedelta(seconds=1)
    async with async_session() as db:
        await db.execute(
            update(LoginSession)
            .where(LoginSession.account_id.in_(accounts))
            .values(expires_at=past)
        )
        await db.commit()

    login = {"email": account["email"], "password": account["password"]}
    await client.post("/auth/login", json=login)
    await client.post("/auth/login", json=login)

    async with async_session() as db:
        left = list(
            await db.scalars(
                select(LoginSession.account_id).where(
                    LoginSession.account_id.in_(accounts)
                )
            )
        )
    # Two live sessions of this account, and the other account is not touched.
    assert sorted(left) == sorted([accounts[0], accounts[0], accounts[1]])
