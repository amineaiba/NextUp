import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core import security
from app.core.db import async_session
from app.main import app
from app.models import RateLimitHit
from app.services import session_service
from tests.conftest import SignUpOwner


def _signup_body() -> dict[str, str]:
    return {
        "business_name": "Test Clinic",
        "name": "Sam Owner",
        "email": f"{uuid.uuid4()}@test.dev",
        "password": "correct horse",
    }


def _invite_body() -> dict[str, str]:
    return {
        "token": "no-such-invite",
        "name": "Nadia Staff",
        "email": f"{uuid.uuid4()}@test.dev",
        "password": "correct horse",
    }


def _no_hashing(password: str) -> str:
    raise AssertionError("hashed a password after the limit was reached")


async def test_the_eleventh_signup_of_an_address_is_refused(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    monkeypatch: pytest.MonkeyPatch,
):
    for _ in range(10):
        await sign_up_owner()
    monkeypatch.setattr(security, "hash_password", _no_hashing)

    refused = await client.post("/auth/signup", json=_signup_body())

    assert refused.status_code == 429
    assert refused.json() == {"detail": "Too many tries, wait and try again"}
    assert 0 < int(refused.headers["Retry-After"]) <= 3600


async def test_failed_invite_accepts_count(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    for _ in range(10):
        response = await client.post("/staff/invites/accept", json=_invite_body())
        assert response.status_code == 404
    monkeypatch.setattr(security, "hash_password", _no_hashing)

    refused = await client.post("/staff/invites/accept", json=_invite_body())

    assert refused.status_code == 429


async def test_ten_wrong_passwords_lock_that_email_for_that_address(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account, other = await sign_up_owner(), await sign_up_owner()
    right = {"email": account["email"], "password": account["password"]}
    wrong = {"email": account["email"].upper(), "password": "wrong password"}
    for _ in range(10):
        assert (await client.post("/auth/login", json=wrong)).status_code == 401

    refused = await client.post("/auth/login", json=right)

    assert refused.status_code == 429
    assert 0 < int(refused.headers["Retry-After"]) <= 900
    other_login = {"email": other["email"], "password": other["password"]}
    assert (await client.post("/auth/login", json=other_login)).status_code == 200
    transport = ASGITransport(app=app, client=(str(uuid.uuid4()), 1))
    async with AsyncClient(transport=transport, base_url="https://testserver") as far:
        assert (await far.post("/auth/login", json=right)).status_code == 200


async def test_failures_on_many_emails_lock_the_address(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    monkeypatch: pytest.MonkeyPatch,
):
    account = await sign_up_owner()
    monkeypatch.setattr(session_service, "ADDRESS_FAILURES", 3)
    for _ in range(3):
        guess = {"email": f"{uuid.uuid4()}@test.dev", "password": "wrong password"}
        assert (await client.post("/auth/login", json=guess)).status_code == 401

    right = {"email": account["email"], "password": account["password"]}

    assert (await client.post("/auth/login", json=right)).status_code == 429


async def test_good_logins_do_not_count(
    client: AsyncClient,
    sign_up_owner: SignUpOwner,
    monkeypatch: pytest.MonkeyPatch,
):
    account = await sign_up_owner()
    monkeypatch.setattr(session_service, "EMAIL_FAILURES", 2)
    monkeypatch.setattr(session_service, "ADDRESS_FAILURES", 2)
    right = {"email": account["email"], "password": account["password"]}

    for _ in range(4):
        assert (await client.post("/auth/login", json=right)).status_code == 200


async def test_the_raw_address_and_email_are_not_saved(client: AsyncClient):
    address, email = str(uuid.uuid4()), f"{uuid.uuid4()}@test.dev"
    transport = ASGITransport(app=app, client=(address, 1))
    async with AsyncClient(transport=transport, base_url="https://testserver") as far:
        await far.post("/auth/login", json={"email": email, "password": "wrong one"})

    async with async_session() as db:
        saved = set(await db.scalars(select(RateLimitHit.key_hash)))

    assert security.hash_token(f"login-address:{address}") in saved
    assert not any(address in key or email in key for key in saved)
