"""Write ten lessons for every catalog skill.

The builder in ``app.domain.lessons`` is the source of the text. This module
saves that text so a later path can read it. A skill whose first and seventh
titles already match is left as it is.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.lessons import LESSON_COUNT, build_lessons
from app.domain.skill_graph import SkillCatalog
from app.models.lesson import SkillLesson
from app.repositories.lesson_repository import LessonRepository


def seed_lessons(session: Session, catalog: SkillCatalog) -> int:
    stored = _titles(session)
    repository = LessonRepository(session)
    for item in catalog.parent_first():
        foundation = None if item.parent_id is None else catalog.require(item.parent_id).name
        expected = _markers(item.name, foundation)
        if stored.get(item.id) == expected:
            continue
        repository.replace(item.id, None, build_lessons(item.name, foundation))
    return len(catalog.skills)


def _markers(name: str, foundation: str | None) -> tuple[str, str]:
    first = f"The basics of {name}"
    seventh = f"{name} stands on its own" if foundation is None else f"How {name} uses {foundation}"
    return first, seventh


def _titles(session: Session) -> dict[int, tuple[str, str] | None]:
    statement = select(SkillLesson.skill_id, SkillLesson.number, SkillLesson.title).where(
        SkillLesson.skill_id.is_not(None)
    )
    grouped: dict[int, dict[int, str]] = {}
    for skill_id, number, title in session.execute(statement):
        if skill_id is None:
            continue
        grouped.setdefault(skill_id, {})[number] = title
    ready: dict[int, tuple[str, str] | None] = {}
    for skill_id, numbers in grouped.items():
        if len(numbers) == LESSON_COUNT and 1 in numbers and 7 in numbers:
            ready[skill_id] = (numbers[1], numbers[7])
        else:
            ready[skill_id] = None
    return ready
