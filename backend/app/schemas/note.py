from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator


class NoteLink(BaseModel):
    title: str = Field(default="", max_length=120)
    url: str = Field(min_length=4, max_length=1000)

    @field_validator("title", "url")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_url(self) -> "NoteLink":
        parsed = urlparse(self.url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Links must start with http:// or https:// and include a domain.")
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
