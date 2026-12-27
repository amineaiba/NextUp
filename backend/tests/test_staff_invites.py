import asyncio
import json
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.core import security
from app.core.db import async_session
from app.models import Account, Invite
from tests.conftest import LogInStaff, SignUpOwner

REFUSED = (404, {"detail": "Invite not found"})


def _person(token: str, **changes: str) -> dict[str, str]:
    return {
        "token": token,
        "name": "Nadia Staff",
        "email": f"{uuid.uuid4()}@test.dev",
        "password": "correct horse",
        **changes,
    }


async def _invite(client: AsyncClient) -> str:
    response = await client.post("/staff/invites")
    assert response.status_code == 201, response.text
    return response.json()["token"]


async def test_a_new_person_becomes_staff_with_an_invite(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    token = await _invite(client)
    client.cookies.clear()
    body = _person(token, name="  Nadia ", email=f"Nadia.{uuid.uuid4()}@Test.DEV")

    accepted = await client.post("/staff/invites/accept", json=body)

    assert accepted.status_code == 201, accepted.text
    account = accepted.json()
    assert account == {
        "id": account["id"],
        "business_id": owner["business_id"],
        "name": "Nadia",
        "email": body["email"].lower(),
        "role": "staff",
    }
    assert (await client.get("/auth/me")).json() == account
    client.cookies.clear()
    login = {"email": body["email"], "password": body["password"]}
    assert (await client.post("/auth/login", json=login)).status_code == 200


async def test_database_keeps_only_the_hash_of_an_invite_token(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()

    token = await _invite(client)

    async with async_session() as db:
        mine = Invite.business_id == uuid.UUID(owner["business_id"])
        saved = await db.scalar(select(Invite).where(mine))
    assert saved.token_hash == security.hash_token(token)
    assert token not in saved.token_hash


async def _accept(client: AsyncClient, body: dict[str, str]):
    return await client.post("/staff/invites/accept", json=body)


async def _expire_in(business_id: str, left: timedelta) -> None:
    async with async_session() as db:
        await db.execute(
            update(Invite)
            .where(Invite.business_id == uuid.UUID(business_id))
            .values(expires_at=datetime.now(UTC) + left)
        )
        await db.commit()


async def _staff_count(business_id: str) -> int:
    async with async_session() as db:
        return await db.scalar(
            select(func.count())
            .select_from(Account)
            .where(
                Account.business_id == uuid.UUID(business_id), Account.role == "staff"
            )
        )


async def test_an_invite_lives_for_7_days(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    await _invite(client)

    async with async_session() as db:
        mine = Invite.business_id == uuid.UUID(owner["business_id"])
        expires_at = await db.scalar(select(Invite.expires_at).where(mine))

    lifetime = expires_at - datetime.now(UTC)
    assert timedelta(days=6, hours=23) < lifetime <= timedelta(days=7, minutes=1)


async def test_used_expired_and_unknown_invites_look_the_same(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    expired = await _invite(client)
    await _expire_in(owner["business_id"], timedelta(seconds=-1))
    used = await _invite(client)
    assert (await _accept(client, _person(used))).status_code == 201
    client.cookies.clear()

    for token in (used, expired, "made-up-token"):
        response = await _accept(client, _person(token))

        assert (response.status_code, response.json()) == REFUSED
        assert "set-cookie" not in response.headers

    assert await _staff_count(owner["business_id"]) == 1


async def test_a_used_email_does_not_use_up_the_invite(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    token = await _invite(client)
    client.cookies.clear()

    refused = await _accept(client, _person(token, email=owner["email"].upper()))

    assert refused.status_code == 409
    assert refused.json() == {"detail": "This email already has an account"}
    assert "set-cookie" not in refused.headers
    assert (await _accept(client, _person(token))).status_code == 201


async def test_ten_people_with_one_invite_make_one_account(
    client: AsyncClient, sign_up_owner: SignUpOwner, monkeypatch: pytest.MonkeyPatch
):
    owner = await sign_up_owner()
    token = await _invite(client)
    # A real hash per caller spreads them out and hides a race.
    hashed = security.hash_password("correct horse")
    monkeypatch.setattr(security, "hash_password", lambda _: hashed)
    # Opening a connection is slow too, so fill the pool first.
    await asyncio.gather(*(_staff_count(owner["business_id"]) for _ in range(10)))

    responses = await asyncio.gather(
        *(_accept(client, _person(token)) for _ in range(10))
    )

    assert sorted(r.status_code for r in responses) == [201] + [404] * 9
    assert await _staff_count(owner["business_id"]) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"token": "x" * 129},
        {"token": "lone \ud800 surrogate"},
        {"name": "   "},
        {"email": "not-an-email"},
        {"password": "1234567"},
        {"password": "x" * 129},
    ],
)
async def test_bad_input_is_refused(client: AsyncClient, change: dict[str, str]):
    body = {**_person("made-up-token"), **change}

    # json= cannot encode a lone surrogate, so send the escaped text.
    response = await client.post(
        "/staff/invites/accept",
        content=json.dumps(body),
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422


async def test_only_an_owner_can_invite(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    owner = await sign_up_owner()
    await log_in_staff(owner["business_id"])

    assert (await client.post("/staff/invites")).status_code == 403
    client.cookies.clear()
    assert (await client.post("/staff/invites")).status_code == 401
