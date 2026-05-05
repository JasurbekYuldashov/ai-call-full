"""Auth schemalari."""
from pydantic import BaseModel, EmailStr, Field


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=2, max_length=255)
    locale: str = Field(default="uz", pattern=r"^(uz|ru|en)$")


class RefreshIn(BaseModel):
    refresh_token: str


class VerifyIn(BaseModel):
    token: str


class ResendVerifyIn(BaseModel):
    email: EmailStr


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class OrganizationOut(BaseModel):
    id: int
    name: str
    slug: str
    locale: str
    status: str

    model_config = {"from_attributes": True}


class UserMe(BaseModel):
    id: int
    email: EmailStr
    full_name: str | None
    role: str
    is_active: bool
    is_email_verified: bool
    locale: str
    organization_id: int | None
    organization: OrganizationOut | None = None

    model_config = {"from_attributes": True}


class SignupOut(BaseModel):
    user_id: int
    organization_id: int
    email_sent: bool
    message: str
