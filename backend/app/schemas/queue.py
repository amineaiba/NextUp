import uuid

from pydantic import BaseModel, ConfigDict

from app.models.enums import QueueStatus


class QueueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_id: uuid.UUID
    status: QueueStatus
