import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.core import security
from app.core.config import settings
from app.core.db import async_session
from app.models import Account, Business, LoginSession
from tests.conftest import SignUpOwner

COOKIE = "session"


def _body(**changes: str) -> dict[str, str]:
    return {
        "business_name": "Test Clinic",
        "name": "Sam Owner",
        "email": f"{uuid.uuid4()}@test.dev",
        "password": "correct horse",
        **changes,
    }


async def _count(model: type, *where) -> int:
    async with async_session() as db:
        return await db.scalar(select(func.count()).select_from(model).where(*where))


async def test_signup_makes_an_owner_who_is_logged_in(client: AsyncClient):
    body = _body(business_name="  Clinic Nour  ", name=" Sam ")

    created = await client.post("/auth/signup", json=body)

    assert created.status_code == 201
    account = created.json()
    assert account == {
        "id": account["id"],
        "business_id": account["business_id"],
        "name": "Sam",
        "email": body["email"],
        "role": "owner",
    }
    me = await client.get("/auth/me")
    assert me.status_code == 200
    assert me.json() == account
    async with async_session() as db:
        business = await db.get(Business, uuid.UUID(account["business_id"]))
        assert business.name == "Clinic Nour"


async def test_email_is_stored_in_lower_case(sign_up_owner: SignUpOwner):
    email = f"Sam.{uuid.uuid4()}@Test.DEV"

    account = await sign_up_owner(email=email)

    assert account["email"] == email.lower()


@pytest.mark.parametrize("change_case", [str, str.upper])
async def test_used_email_is_refused_in_any_case(
    client: AsyncClient, sign_up_owner: SignUpOwner, change_case
):
    account = await sign_up_owner()
    business_name = f"Second {uuid.uuid4()}"

    refused = await client.post(
        "/auth/signup",
        json=_body(email=change_case(account["email"]), business_name=business_name),
    )

    assert refused.status_code == 409
    assert refused.json() == {"detail": "This email already has an account"}
    assert "set-cookie" not in refused.headers
    # The owner and the business are saved together or not at all.
    assert await _count(Business, Business.name == business_name) == 0


async def test_ten_signups_at_once_with_one_email_give_one_account(
    client: AsyncClient,
):
    body = _body()

    responses = await asyncio.gather(
        *(client.post("/auth/signup", json=body) for _ in range(10))
    )

    assert sorted(r.status_code for r in responses) == [201] + [409] * 9
    assert await _count(Account, Account.email == body["email"]) == 1


async def test_database_holds_no_readable_password_or_token(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    account = await sign_up_owner()
    token = client.cookies[COOKIE]

    async with async_session() as db:
        saved = await db.get(Account, uuid.UUID(account["id"]))
        login = await db.scalar(
            select(LoginSession).where(LoginSession.account_id == saved.id)
        )

    assert account["password"] not in saved.password_hash
    assert saved.password_hash.startswith("scrypt$")
    assert login.token_hash != token
    assert login.token_hash == security.hash_token(token)


async def test_same_password_gets_a_different_hash(sign_up_owner: SignUpOwner):
    first = await sign_up_owner()
    second = await sign_up_owner()

    async with async_session() as db:
        hashes = [
            (await db.get(Account, uuid.UUID(a["id"]))).password_hash
            for a in (first, second)
        ]

    assert hashes[0] != hashes[1]


@pytest.mark.parametrize("secure", [True, False])
async def test_session_cookie_flags(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, secure: bool
):
    monkeypatch.setattr(settings, "cookie_secure", secure)

    response = await client.post("/auth/signup", json=_body())

    name, *flags = response.headers["set-cookie"].split("; ")
    assert name.startswith(f"{COOKIE}=")
    flags = {flag.lower() for flag in flags}
    assert {"httponly", "samesite=lax", "path=/", "max-age=2592000"} <= flags
    assert ("secure" in flags) is secure


@pytest.mark.parametrize(
    "change",
    [
        {"password": "1234567"},
        {"password": "x" * 129},
        {"email": "not-an-email"},
        {"name": "   "},
        {"name": "x" * 81},
        {"business_name": ""},
        {"business_name": "nul\x00byte"},
    ],
)
async def test_bad_signup_input_is_refused(client: AsyncClient, change: dict):
    response = await client.post("/auth/signup", json=_body(**change))

    assert response.status_code == 422


@pytest.mark.parametrize("password", ["12345678", "x" * 128])
async def test_password_length_limits_are_accepted(
    sign_up_owner: SignUpOwner, password: str
):
    await sign_up_owner(password=password)
