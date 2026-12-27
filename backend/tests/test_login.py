import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.core import security
from app.core.config import settings
from app.core.db import async_session
from app.core.exceptions import OwnerOnly
from app.models import Account, LoginSession
from app.models.enums import AccountRole
from app.routers.deps import current_owner
from tests.conftest import SignUpOwner

COOKIE = "session"
WRONG = {"detail": "Wrong email or password"}


async def _update_account(account_id: str, **values) -> None:
    async with async_session() as db:
        await db.execute(
            update(Account).where(Account.id == uuid.UUID(account_id)).values(**values)
        )
        await db.commit()


async def _login_as(client: AsyncClient, account: dict[str, str], **changes):
    body = {"email": account["email"], "password": account["password"], **changes}
    return await client.post("/auth/login", json=body)


async def _me_with_cookie(client: AsyncClient, token: str) -> int:
    client.cookies.clear()
    client.cookies.set(COOKIE, token)
    return (await client.get("/auth/me")).status_code


async def test_login_starts_a_new_session(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account = await sign_up_owner()
    client.cookies.clear()

    response = await _login_as(client, account, email=account["email"].upper())

    assert response.status_code == 200
    assert response.json()["id"] == account["id"]
    assert (await client.get("/auth/me")).json() == response.json()


async def test_unknown_email_and_wrong_password_look_the_same(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    monkeypatch: pytest.MonkeyPatch,
):
    account = await sign_up_owner()
    client.cookies.clear()
    checked: list[str] = []
    check_password = security.check_password

    def spy(password: str, password_hash: str) -> bool:
        checked.append(password_hash)
        return check_password(password, password_hash)

    monkeypatch.setattr(security, "check_password", spy)

    for changes in ({"password": "wrong password"}, {"email": "nobody@test.dev"}):
        response = await _login_as(client, account, **changes)

        assert (response.status_code, response.json()) == (401, WRONG)
        assert "set-cookie" not in response.headers

    # Both cases paid for one scrypt check, so they take about the same time.
    assert len(checked) == 2
    assert all(password_hash.startswith("scrypt$") for password_hash in checked)


async def test_inactive_account_cannot_log_in_or_use_its_session(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account = await sign_up_owner()

    await _update_account(account["id"], is_active=False)

    assert (await client.get("/auth/me")).status_code == 401
    response = await _login_as(client, account)
    assert (response.status_code, response.json()) == (401, WRONG)


async def test_logout_ends_the_session(client: AsyncClient, sign_up_owner: SignUpOwner):
    await sign_up_owner()
    token = client.cookies[COOKIE]

    response = await client.post("/auth/logout")

    assert response.status_code == 204
    assert COOKIE not in client.cookies
    assert await _me_with_cookie(client, token) == 401


async def test_logout_keeps_the_other_devices_logged_in(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account = await sign_up_owner()
    first_device = client.cookies[COOKIE]
    client.cookies.clear()
    await _login_as(client, account)

    await client.post("/auth/logout")

    assert await _me_with_cookie(client, first_device) == 200


async def test_logout_without_a_session_is_fine(client: AsyncClient):
    assert (await client.post("/auth/logout")).status_code == 204


async def test_session_ends_after_30_days(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account = await sign_up_owner()
    mine = LoginSession.account_id == uuid.UUID(account["id"])
    async with async_session() as db:
        expires_at = await db.scalar(select(LoginSession.expires_at).where(mine))
        lifetime = expires_at - datetime.now(UTC)
        assert timedelta(days=29, hours=23) < lifetime <= timedelta(days=30, minutes=1)

        past = datetime.now(UTC) - timedelta(seconds=1)
        await db.execute(update(LoginSession).where(mine).values(expires_at=past))
        await db.commit()

    assert (await client.get("/auth/me")).status_code == 401


@pytest.mark.parametrize("cookie", [None, "made-up-token"])
async def test_me_needs_a_session(client: AsyncClient, cookie: str | None):
    if cookie:
        client.cookies.set(COOKIE, cookie)

    response = await client.get("/auth/me")

    assert (response.status_code, response.json()) == (401, {"detail": "Not logged in"})


async def test_only_an_owner_passes_the_owner_check():
    owner = Account(role=AccountRole.OWNER)

    assert await current_owner(owner) is owner
    with pytest.raises(OwnerOnly) as refused:
        await current_owner(Account(role=AccountRole.STAFF))
    assert refused.value.status_code == 403


async def test_passwords_are_hashed_outside_the_event_loop(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    monkeypatch: pytest.MonkeyPatch,
):
    threads: list[threading.Thread] = []
    for name in ("hash_password", "check_password"):
        original = getattr(security, name)

        def spy(*args, original=original):
            threads.append(threading.current_thread())
            return original(*args)

        monkeypatch.setattr(security, name, spy)

    account = await sign_up_owner()
    await _login_as(client, account)

    assert len(threads) == 2
    assert threading.main_thread() not in threads


async def test_logout_clears_the_cookie_with_the_same_flags(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "cookie_secure", True)

    response = await client.post("/auth/logout")

    flags = {flag.lower() for flag in response.headers["set-cookie"].split("; ")}
    assert {"max-age=0", "secure", "httponly", "samesite=lax", "path=/"} <= flags
