import uuid

from pydantic import BaseModel, EmailStr

from app.schemas.entry import EntryResponse


class NextRequest(BaseModel):
    # Required, even as null: it is what makes a double tap safe.
    finishes: uuid.UUID | None


class EntryRequest(BaseModel):
    entry_id: uuid.UUID


class CallRequest(NextRequest):
    entry_id: uuid.UUID


class CalledEntryResponse(EntryResponse):
    # Staff need it to call the person out loud.
    email: EmailStr
