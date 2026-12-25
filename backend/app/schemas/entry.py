import uuid
from datetime import datetime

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
    no_show_count: int
    business_id: uuid.UUID
    business_name: str
    service_id: uuid.UUID
    service_name: str
    counter_label: str | None


class StaffEntryResponse(EntryResponse):
    # Staff need it to call the person out loud.
    name: str


class CurrentClient(StaffEntryResponse):
    no_show_count: int
    called_at: datetime


class BoardEntry(StaffEntryResponse):
    no_show_count: int
    counter_label: str | None
    called_at: datetime | None
