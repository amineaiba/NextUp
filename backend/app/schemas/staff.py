from pydantic import BaseModel, EmailStr, Field

from app.schemas.fields import Name, Password


class InviteResponse(BaseModel):
    token: str


class AcceptInviteRequest(BaseModel):
    token: str = Field(max_length=128)
    name: Name
    email: EmailStr
    password: Password
