"""Named bundles of catalog ids.

These are application shortcuts for the profile screen. They are not part of
``skills.json``. Startup refuses a preset that names an id the catalog does
not contain.
"""

from dataclasses import dataclass

from app.core.exceptions import CatalogError
from app.domain.skill_graph import SkillCatalog


@dataclass(frozen=True, slots=True)
class SkillPreset:
    id: str
    name: str
    description: str
    skill_ids: tuple[int, ...]


PRESETS: tuple[SkillPreset, ...] = (
    SkillPreset(
        id="angular-frontend",
        name="Angular frontend",
        description=(
            "Catalog skills for an Angular interface: the framework, its parents, and the page."
        ),
        skill_ids=(181, 26, 7, 21, 22, 129),
    ),
    SkillPreset(
        id="python-api",
        name="Python API",
        description="Catalog skills for a Python HTTP API: the language, FastAPI, REST, and SQL.",
        skill_ids=(75, 430, 377, 92),
    ),
)


def ensure_presets(catalog: SkillCatalog) -> None:
    missing = [
        (preset.id, skill_id)
        for preset in PRESETS
        for skill_id in preset.skill_ids
        if skill_id not in catalog.by_id
    ]
    if missing:
        raise CatalogError(f"Presets reference unknown skills: {missing}")
