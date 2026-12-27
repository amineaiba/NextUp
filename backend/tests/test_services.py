import uuid

from httpx import AsyncClient

from tests.conftest import SignUpOwner


async def _create(client: AsyncClient, name: str) -> dict[str, str]:
    response = await client.post("/services", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


async def test_owner_creates_and_lists_services(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    await sign_up_owner()

    xray = await _create(client, "  X-ray ")
    consultation = await _create(client, "Consultation")

    assert xray == {"id": xray["id"], "name": "X-ray"}
    response = await client.get("/services")
    assert response.status_code == 200
    assert response.json() == [consultation, xray]


async def test_owner_renames_a_service(client: AsyncClient, sign_up_owner: SignUpOwner):
    await sign_up_owner()
    service = await _create(client, "Consultation")

    response = await client.patch(
        f"/services/{service['id']}", json={"name": " Check-up "}
    )

    renamed = {"id": service["id"], "name": "Check-up"}
    assert (response.status_code, response.json()) == (200, renamed)
    assert (await client.get("/services")).json() == [renamed]


async def test_service_of_another_business_is_not_found(
    client: AsyncClient, sign_up_owner: SignUpOwner
):
    owner = await sign_up_owner()
    theirs = await _create(client, "Consultation")
    await sign_up_owner()

    for service_id in (theirs["id"], str(uuid.uuid4())):
        response = await client.patch(f"/services/{service_id}", json={"name": "Mine"})

        assert response.status_code == 404
        assert response.json() == {"detail": "Service not found"}

    assert (await client.get("/services")).json() == []
    await client.post("/auth/login", json=owner)
    assert (await client.get("/services")).json() == [theirs]
