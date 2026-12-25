import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DisplayCall(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_number: int
    counter_label: str
    called_at: datetime


class DisplayQueue(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_name: str
    waiting: int
    called: list[DisplayCall]


class Display(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    queues: list[DisplayQueue]
