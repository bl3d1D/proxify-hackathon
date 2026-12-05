from datetime import date, datetime

from pydantic import BaseModel, Field


class StepRead(BaseModel):
    id: int
    path_id: int
    skill_id: int | None
    custom_name: str | None
    title: str
    description: str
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
    next_step: StepRead | None
    events: list[EventRead]


class Reschedule(BaseModel):
    weekly_minutes: int = Field(ge=30, le=2400)
    as_of: date
    missed_days: int = Field(ge=0, le=60)
