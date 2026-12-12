from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.profile import Proficiency


class GoalKind(StrEnum):
    role = "role"
    project = "project"
    stack = "stack"


class GoalSkillWrite(BaseModel):
    skill_id: int | None = None
    custom_name: str | None = Field(default=None, max_length=200)
    required_proficiency: Proficiency = Proficiency.beginner

    @model_validator(mode="after")
    def one_identity(self) -> "GoalSkillWrite":
        custom = self.custom_name.strip() if self.custom_name is not None else None
        if custom == "":
            custom = None
        if (self.skill_id is not None) == (custom is not None):
            raise ValueError("Provide a catalog skill or a custom name, not both.")
        self.custom_name = custom
        return self


class StartingSkillWrite(BaseModel):
    skill_id: int | None = None
    custom_name: str | None = Field(default=None, max_length=200)
    proficiency: Proficiency = Proficiency.beginner

    @model_validator(mode="after")
    def one_identity(self) -> "StartingSkillWrite":
        custom = self.custom_name.strip() if self.custom_name is not None else None
        if custom == "":
            custom = None
        if (self.skill_id is not None) == (custom is not None):
            raise ValueError("Provide a catalog skill or a custom name, not both.")
        self.custom_name = custom
        return self


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    kind: GoalKind
    description: str = Field(default="", max_length=500)
    skills: list[GoalSkillWrite] = Field(default_factory=list)
    starting_skills: list[StartingSkillWrite] = Field(default_factory=list)

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def title_present(self) -> "GoalCreate":
        if not self.title:
            raise ValueError("Title is required.")
        return self


class GoalSkillRead(BaseModel):
    skill_id: int | None
    name: str
    custom_name: str | None
    required_proficiency: Proficiency


class StartingSkillRead(BaseModel):
    skill_id: int | None
    name: str
    custom_name: str | None
    proficiency: Proficiency


class GoalRead(BaseModel):
    id: int
    profile_id: int
    title: str
    kind: GoalKind
    description: str
    skills: list[GoalSkillRead]
    starting_skills: list[StartingSkillRead] = Field(default_factory=list)


class GapItemRead(BaseModel):
    skill_id: int | None
    custom_name: str | None
    name: str
    transfer: str
    reason: str
    hops: int | None = None
    required_proficiency: str | None = None
    held_proficiency: str | None = None
    origin: str


class GapAnalysisRead(BaseModel):
    id: int
    goal_id: int
    source: str
    fresh: bool
    missing: list[GapItemRead]
    transferable: list[GapItemRead]
    refresh: list[GapItemRead]
    skip: list[GapItemRead]
    unrelated: list[GapItemRead]


class StoredGapItem(BaseModel):
    skill_id: int | None = None
    custom_name: str | None = None
    name: str
    transfer: str
    bucket: str
    reason: str
    hops: int | None = None
    required_proficiency: str | None = None
    held_proficiency: str | None = None
    origin: str = "graph"
    included: bool = True


class StoredGap(BaseModel):
    items: list[StoredGapItem]


class UpskillSuggestionRead(BaseModel):
    skill_id: int | None
    custom_name: str | None
    name: str
    current_proficiency: Proficiency
    next_proficiency: Proficiency
    target_proficiency: Proficiency
    levels_to_expert: int
    has_active_goal: bool
    reason: str


class UpskillCheckRead(BaseModel):
    profile_id: int
    checked_skills: int
    suggestions: list[UpskillSuggestionRead]
