import uuid

from httpx import AsyncClient
from sqlalchemy import func, select

from app.core.db import async_session
from app.models import Account, LoginSession
from tests.conftest import LogInStaff, SignUpOwner

COOKIE = "session"


async def _hire(client: AsyncClient, name: str = "Nadia Staff") -> dict[str, str]:
    """Invite and accept as the logged-in owner, who stays logged in."""
    owner_token = client.cookies[COOKIE]
    invite = (await client.post("/staff/invites")).json()["token"]
    body = {
        "token": invite,
        "name": name,
        "email": f"{uuid.uuid4()}@test.dev",
        "password": "correct horse",
    }
    client.cookies.clear()
    account = (await client.post("/staff/invites/accept", json=body)).json()
    session_token = client.cookies[COOKIE]
    _use(client, owner_token)
    return {**account, "password": body["password"], "session": session_token}


def _use(client: AsyncClient, session_token: str) -> None:
    client.cookies.clear()
    client.cookies.set(COOKIE, session_token)


async def _staff_ids(client: AsyncClient) -> list[str]:
    response = await client.get("/staff")
    assert response.status_code == 200, response.text
    return [person["id"] for person in response.json()]


async def test_owner_sees_the_staff_by_name(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    zoe = await _hire(client, "Zoe")
    amel = await _hire(client, "Amel")

    response = await client.get("/staff")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": person["id"],
            "business_id": owner["business_id"],
            "name": person["name"],
            "email": person["email"],
            "role": "staff",
        }
        for person in (amel, zoe)
    ]


async def test_removed_staff_lose_access_at_once(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    gone = await _hire(client)
    stays = await _hire(client)

    response = await client.delete(f"/staff/{gone['id']}")

    assert response.status_code == 204
    assert await _staff_ids(client) == [stays["id"]]
    _use(client, stays["session"])
    assert (await client.get("/auth/me")).status_code == 200
    _use(client, gone["session"])
    assert (await client.get("/auth/me")).status_code == 401
    login = {"email": gone["email"], "password": gone["password"]}
    refused = await client.post("/auth/login", json=login)
    assert (refused.status_code, refused.json()) == (
        401,
        {"detail": "Wrong email or password"},
    )


async def test_removal_keeps_the_row_and_drops_the_sessions(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    gone = await _hire(client)

    await client.delete(f"/staff/{gone['id']}")

    async with async_session() as db:
        account = await db.get(Account, uuid.UUID(gone["id"]))
        sessions = await db.scalar(
            select(func.count())
            .select_from(LoginSession)
            .where(LoginSession.account_id == account.id)
        )
    assert (account.is_active, sessions) == (False, 0)
    # The email stays taken.
    body = {
        "business_name": "Other",
        "name": "Other",
        "email": gone["email"],
        "password": "correct horse",
    }
    assert (await client.post("/auth/signup", json=body)).status_code == 409


async def test_an_owner_cannot_remove_themselves(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()

    response = await client.delete(f"/staff/{owner['id']}")

    assert (response.status_code, response.json()) == (
        409,
        {"detail": "An owner cannot be removed"},
    )
    assert (await client.get("/auth/me")).status_code == 200


async def test_another_business_cannot_see_or_remove_staff(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()
    theirs = await _hire(client)
    await sign_up_owner()

    assert await _staff_ids(client) == []
    for account_id in (theirs["id"], str(uuid.uuid4())):
        response = await client.delete(f"/staff/{account_id}")

        assert (response.status_code, response.json()) == (
            404,
            {"detail": "Staff member not found"},
        )
    _use(client, theirs["session"])
    assert (await client.get("/auth/me")).status_code == 200


async def test_staff_cannot_list_or_remove(
    client: AsyncClient, sign_up_owner: SignUpOwner, log_in_staff: LogInStaff
):
    await sign_up_owner()
    colleague = await _hire(client)
    await log_in_staff(colleague["business_id"])

    assert (await client.get("/staff")).status_code == 403
    assert (await client.delete(f"/staff/{colleague['id']}")).status_code == 403
    client.cookies.clear()
    assert (await client.get("/staff")).status_code == 401
    assert (await client.delete(f"/staff/{colleague['id']}")).status_code == 401
