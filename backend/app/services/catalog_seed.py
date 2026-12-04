"""Copy the in-memory catalog into the skills table.

The JSON file stays the source of truth. The table exists so a profile skill
can use a foreign key. Re-running this updates names and parents; it does not
invent rows that are not in the file.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.skill_graph import SkillCatalog
from app.models.skill import Skill


def seed_skills(session: Session, catalog: SkillCatalog) -> None:
    existing = {skill.id: skill for skill in session.scalars(select(Skill)).all()}
    for item in catalog.parent_first():
        row = existing.get(item.id)
        if row is None:
            row = Skill(id=item.id, name=item.name, parent_id=item.parent_id)
            session.add(row)
            existing[item.id] = row
        else:
            row.name = item.name
            row.parent_id = item.parent_id
    session.flush()
