from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class StepRead(BaseModel):
    id: int
    path_id: int
    skill_id: int | None
    custom_name: str | None
    title: str
    description: str
    objectives: list[str] = Field(default_factory=list)
    exercise: str = ""
    estimated_minutes: int
    position: int
    transfer: str
    reason: str
    status: str
    scheduled_start: date
    completed_at: datetime | None
    prerequisite_step_ids: list[int]


class PathRead(BaseModel):
    id: int
    goal_id: int
    analysis_id: int
    version: int
    total_estimated_minutes: int
    weekly_minutes: int
    anchor_date: date
    ai_status: str
    fallback_reason: str = ""
    critic_document: str = ""
    steps: list[StepRead]


class EventRead(BaseModel):
    id: int
    step_id: int
    from_status: str
    to_status: str
    note: str
    created_at: datetime


class ProgressRead(BaseModel):
    path_id: int
    completed: int
    total: int
    lessons_learned: int
    lessons_total: int
    percent: int
    next_step: StepRead | None
    events: list[EventRead]


class QuestionRead(BaseModel):
    prompt: str
    choices: list[str]


class LessonRead(BaseModel):
    number: int
    title: str
    paragraphs: list[str]
    questions: list[QuestionRead]
    learned: bool
    open: bool


class LessonsRead(BaseModel):
    step_id: int
    skill: str
    lessons_learned: int
    lessons_total: int
    goal_percent: int
    lessons: list[LessonRead]


class LessonAnswers(BaseModel):
    choices: list[int] = Field(min_length=1, max_length=3)


class LessonResult(BaseModel):
    learned: bool
    wrong: list[int]
    lessons_learned: int
    lessons_total: int
    goal_percent: int
    step_completed: bool


class Reschedule(BaseModel):
    weekly_minutes: int = Field(ge=30, le=2400)
    as_of: date
    missed_days: int = Field(ge=0, le=60)


class PathStepAdd(BaseModel):
    skill_id: int | None = None
    custom_name: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def one_identity(self) -> "PathStepAdd":
        custom = self.custom_name.strip() if self.custom_name is not None else None
        if custom == "":
            custom = None
        if (self.skill_id is not None) == (custom is not None):
            raise ValueError("Provide either a catalog skill or a custom name.")
        self.custom_name = custom
        return self


class CoachRequest(BaseModel):
    question: str = Field(min_length=2, max_length=600)
    lesson_number: int | None = Field(default=None, ge=1, le=10)
    simulate_failure: bool = False


class CoachResponse(BaseModel):
    answer: str
    source: str
    model: str
    fallback_reason: str = ""


class AgentStatusRead(BaseModel):
    enabled: bool
    provider_mode: str
    model: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class CareerChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    current_route: str = Field(default="", max_length=120)
    simulate_failure: bool = False


class CareerChatResponse(BaseModel):
    reply: str
    source: str
    model: str
    fallback_reason: str = ""
