import pytest
from httpx import AsyncClient

PASSWORD = "hunter2"


@pytest.mark.parametrize(
    "body",
    [
        {"business_name": "Clinic", "name": "Sam", "password": PASSWORD},
        {
            "business_name": "Clinic",
            "name": "Sam",
            "email": "sam@test.dev",
            "password": PASSWORD,
        },
    ],
    ids=["missing field echoes the whole body", "short password"],
)
async def test_a_typed_password_is_never_sent_back(client: AsyncClient, body: dict):
    response = await client.post("/auth/signup", json=body)

    assert response.status_code == 422
    assert PASSWORD not in response.text
    for error in response.json()["detail"]:
        assert {"type", "loc", "msg"} <= error.keys()
        assert "input" not in error


@pytest.mark.parametrize(
    ("path", "body"),
    [
        (
            "/auth/signup",
            r'{"business_name": "\ud800", "name": "Sam",'
            r' "email": "sam@test.dev", "password": "correct horse"}',
        ),
        (
            "/auth/signup",
            r'{"business_name": "Clinic", "name": "Sam",'
            r' "email": "sam@test.dev", "password": "correct horse \ud800"}',
        ),
        ("/auth/login", r'{"email": "sam@test.dev", "password": "\ud800"}'),
    ],
    ids=["name", "new password", "login password"],
)
async def test_a_broken_unicode_character_is_refused(
    client: AsyncClient, path: str, body: str
):
    response = await client.post(
        path, content=body, headers={"content-type": "application/json"}
    )

    assert response.status_code == 422, response.text
