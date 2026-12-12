import re
from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator

_HOST_RE = re.compile(
    r"^(localhost|(\d{1,3}\.){3}\d{1,3}|([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63})$",
    re.IGNORECASE,
)


class NoteLink(BaseModel):
    title: str = Field(default="", max_length=120)
    url: str = Field(min_length=4, max_length=1000)

    @field_validator("title", "url")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_url(self) -> "NoteLink":
        if any(ch.isspace() for ch in self.url):
            raise ValueError("Links cannot contain spaces.")
        parsed = urlparse(self.url)
        host = parsed.hostname or ""
        if parsed.scheme not in {"http", "https"} or not host or not _HOST_RE.match(host):
            raise ValueError("Enter a valid http:// or https:// URL with a real domain.")
        if not self.title:
            self.title = parsed.netloc
        return self


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(default="", max_length=8000)
    skill_name: str = Field(default="", max_length=120)
    links: list[NoteLink] = Field(default_factory=list, max_length=20)

    @field_validator("title", "content", "skill_name")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def require_title(self) -> "NoteCreate":
        if not self.title:
            raise ValueError("Title is required.")
        return self


class NoteUpdate(NoteCreate):
    pass


class NoteRead(BaseModel):
    id: int
    title: str
    content: str
    skill_name: str
    links: list[NoteLink]
    created_at: datetime
    updated_at: datetime
