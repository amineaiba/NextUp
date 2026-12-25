import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import AccountRole
from app.schemas.fields import Name


class SignupRequest(BaseModel):
    business_name: Name
    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    email: str
    role: AccountRole
