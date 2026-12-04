from pydantic import BaseModel, Field, field_validator, model_validator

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


class AccountUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    current_password: str | None = Field(default=None, max_length=200)
    new_password: str | None = Field(default=None, max_length=200)

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _email(value)

    @field_validator("new_password")
    @classmethod
    def empty_password_means_unchanged(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters.")
        return value

    @model_validator(mode="after")
    def has_a_change(self) -> "AccountUpdate":
        if self.display_name is None and self.email is None and self.new_password is None:
            raise ValueError("Nothing to update.")
        return self


def _email(value: str) -> str:
    cleaned = value.strip().lower()
    if " " in cleaned or cleaned.count("@") != 1:
        raise ValueError("Enter an email address.")
    local, domain = cleaned.split("@", 1)
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("Enter an email address.")
    return cleaned
