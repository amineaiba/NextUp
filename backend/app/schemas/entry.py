import uuid

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.enums import EntryStatus, QueueStatus


class JoinRequest(BaseModel):
    email: EmailStr


class EntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_number: int
    status: EntryStatus


class PlaceResponse(EntryResponse):
    queue_status: QueueStatus
    people_ahead: int
