from pydantic import BaseModel


class SkillRead(BaseModel):
    id: int
    name: str
    parent_id: int | None