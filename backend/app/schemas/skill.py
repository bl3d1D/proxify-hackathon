from pydantic import BaseModel, Field


class SkillRead(BaseModel):
    id: int
    name: str
    parent_id: int | None


class SkillPresetRead(BaseModel):
    id: str
    name: str
    description: str
    skill_ids: tuple[int, ...] = Field(description="Catalog ids. Every id exists in skills.json.")
