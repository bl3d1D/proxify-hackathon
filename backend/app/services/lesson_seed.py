"""Write ten lessons for every catalog skill.

The builder in ``app.domain.lessons`` is the source of the text. This module
saves that text so a later path can read it. A skill whose stored lesson 1
paragraphs and lesson 7 title already match the current builder is left as it is.
"""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.lessons import LESSON_COUNT, build_lessons
from app.domain.skill_graph import SkillCatalog
from app.models.lesson import SkillLesson
from app.repositories.lesson_repository import LessonRepository


def seed_lessons(session: Session, catalog: SkillCatalog) -> int:
    stored = _signatures(session)
    repository = LessonRepository(session)
    for item in catalog.parent_first():
        foundation = None if item.parent_id is None else catalog.require(item.parent_id).name
        built = build_lessons(item.name, foundation)
        expected = (built[0].title, json.dumps(built[0].paragraphs), built[6].title)
        if stored.get(item.id) == expected:
            continue
        repository.replace(item.id, None, built)
    return len(catalog.skills)


def _signatures(session: Session) -> dict[int, tuple[str, str, str] | None]:
    statement = select(
        SkillLesson.skill_id,
        SkillLesson.number,
        SkillLesson.title,
        SkillLesson.paragraphs,
    ).where(SkillLesson.skill_id.is_not(None))
    grouped: dict[int, dict[int, tuple[str, str]]] = {}
    for skill_id, number, title, paragraphs in session.execute(statement):
        if skill_id is None:
            continue
        grouped.setdefault(skill_id, {})[number] = (title, paragraphs)
    ready: dict[int, tuple[str, str, str] | None] = {}
    for skill_id, numbers in grouped.items():
        if len(numbers) == LESSON_COUNT and 1 in numbers and 7 in numbers:
            ready[skill_id] = (numbers[1][0], numbers[1][1], numbers[7][0])
        else:
            ready[skill_id] = None
    return ready
