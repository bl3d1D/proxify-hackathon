from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_catalog
from app.domain.presets import PRESETS
from app.domain.skill_graph import SkillCatalog
from app.schemas.skill import SkillPresetRead, SkillRead

router = APIRouter(prefix="/api", tags=["skills"])

CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]


@router.get("/skills", response_model=list[SkillRead])
def list_skills(catalog: CatalogDep) -> list[SkillRead]:
    ordered = sorted(catalog.skills, key=lambda skill: (skill.name.lower(), skill.id))
    return [SkillRead(id=skill.id, name=skill.name, parent_id=skill.parent_id) for skill in ordered]


@router.get("/skill-presets", response_model=list[SkillPresetRead])
def list_presets() -> list[SkillPresetRead]:
    return [
        SkillPresetRead(
            id=preset.id,
            name=preset.name,
            description=preset.description,
            skill_ids=preset.skill_ids,
        )
        for preset in PRESETS
    ]
