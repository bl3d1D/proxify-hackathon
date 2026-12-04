from pydantic import BaseModel, Field, field_validator

from app.schemas.profile import ProfileRead


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=200)
    display_name: str = Field(min_length=1, max_length=120)
    weekly_minutes: int = Field(default=300, ge=30, le=2400)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _email(value)

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _email(value)


class UserRead(BaseModel):
    id: int
    email: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
    profile: ProfileRead


class SessionRead(BaseModel):
    user: UserRead
    profile: ProfileRead


def _email(value: str) -> str:
    cleaned = value.strip().lower()
    if " " in cleaned or cleaned.count("@") != 1:
        raise ValueError("Enter an email address.")
    local, domain = cleaned.split("@", 1)
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("Enter an email address.")
    return cleaned
