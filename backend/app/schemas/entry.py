import uuid

from pydantic import BaseModel, ConfigDict

from app.models.enums import EntryStatus, QueueStatus
from app.schemas.fields import Name


class JoinRequest(BaseModel):
    name: Name


class EntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_number: int
    status: EntryStatus


class PlaceResponse(EntryResponse):
    queue_status: QueueStatus
    people_ahead: int
    service_name: str
    counter_label: str | None
