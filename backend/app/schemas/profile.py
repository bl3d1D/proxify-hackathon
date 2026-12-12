from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator


class Proficiency(StrEnum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"
    expert = "expert"


class ProfileCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)
    weekly_minutes: int = Field(ge=30, le=2400)

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name is required.")
        return cleaned


class ProfileUpdate(ProfileCreate):
    pass


class ProfileSkillCreate(BaseModel):
    skill_id: int | None = None
    custom_name: str | None = Field(default=None, max_length=200)
    proficiency: Proficiency
    years_experience: float = Field(ge=0, le=60)

    @model_validator(mode="after")
    def one_identity(self) -> "ProfileSkillCreate":
        custom = self.custom_name.strip() if self.custom_name is not None else None
        if custom == "":
            custom = None
        has_catalog_skill = self.skill_id is not None
        has_custom_name = custom is not None
        if has_catalog_skill == has_custom_name:
            raise ValueError("Provide a catalog skill or a custom name, not both.")
        self.custom_name = custom
        return self


class ProfileSkillUpdate(BaseModel):
    proficiency: Proficiency
    years_experience: float = Field(ge=0, le=60)


class ProfileSkillRead(BaseModel):
    id: int
    skill_id: int | None
    skill_name: str | None
    custom_name: str | None
    proficiency: Proficiency
    years_experience: float


class ProfileRead(BaseModel):
    id: int
    display_name: str
    weekly_minutes: int
    skills: list[ProfileSkillRead]


class RadarAxisRead(BaseModel):
    domain: str
    score: int
    matched_skills: list[str]


class ProfileStrengthRead(BaseModel):
    profile_id: int
    axes: list[RadarAxisRead]
