from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.path import AgentStatusRead


class CareerMessageRead(BaseModel):
    id: int
    role: str
    content: str
    source: str
    model: str
    fallback_reason: str
    created_at: datetime


class CareerChatHistoryRead(BaseModel):
    agent: AgentStatusRead
    messages: list[CareerMessageRead]


class CareerChatSend(BaseModel):
    message: str = Field(min_length=2, max_length=1200)
    simulate_failure: bool = False

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def non_empty(self) -> "CareerChatSend":
        if len(self.message) < 2:
            raise ValueError("Enter a question or topic to discuss.")
        return self


class CareerChatReplyRead(BaseModel):
    user_message: CareerMessageRead
    assistant_message: CareerMessageRead
