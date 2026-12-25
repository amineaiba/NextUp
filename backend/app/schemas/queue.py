import uuid

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.enums import EntryStatus, QueueStatus


class JoinRequest(BaseModel):
    email: EmailStr


class CallRequest(BaseModel):
    counter_id: uuid.UUID


class QueueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_id: uuid.UUID
    status: QueueStatus


class EntryResponse(BaseModel):
    # from_attributes: lets Pydantic read a SQLAlchemy object, not just a dict.
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    status: EntryStatus


class CalledEntryResponse(EntryResponse):
    # Staff-facing: they need the email to call the person out loud.
    email: EmailStr


class PositionResponse(EntryResponse):
    # Client-facing poll: the number that matters is how many are still ahead.
    queue_status: QueueStatus
    people_ahead: int
