import uuid

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import Name


class ServiceRequest(BaseModel):
    name: Name


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class CounterRequest(BaseModel):
    label: Name


class CounterChanges(BaseModel):
    # A field that is missing or null stays as it is.
    label: Name | None = None
    is_active: bool | None = None


class HolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class CounterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    is_active: bool
    held_by: HolderResponse | None
