import uuid

from pydantic import BaseModel, ConfigDict


class OpenService(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    queue_id: uuid.UUID
    waiting: int


class BusinessPage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    services: list[OpenService]
