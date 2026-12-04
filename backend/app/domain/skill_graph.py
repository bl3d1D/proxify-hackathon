"""The Proxify skill catalog as an in-memory tree.

``skills.json`` is the source of truth. Each entry has an id, a name, and an
optional ``parent_id``. This module checks that every parent exists and that
the links do not cycle. Walks (ancestors, siblings, descendants) are the only
relationships the file supports. Whether a person has a skill is a profile
fact, and the gap module applies it.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from app.core.exceptions import CatalogError

_REQUIRED_KEYS = frozenset({"id", "name", "parent_id"})


@dataclass(frozen=True, slots=True)
class CatalogSkill:
    id: int
    name: str
    parent_id: int | None


@dataclass(frozen=True, slots=True)
class SkillCatalog:
    skills: tuple[CatalogSkill, ...]
    by_id: dict[int, CatalogSkill]

    @classmethod
    def load(cls, path: Path) -> "SkillCatalog":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CatalogError(f"Skill catalog was not found at {path}.") from exc
        except json.JSONDecodeError as exc:
            raise CatalogError("Skill catalog is not valid JSON.") from exc

        if not isinstance(payload, list) or not payload:
            raise CatalogError("Skill catalog must be a non-empty list.")

        skills: list[CatalogSkill] = []
        seen: set[int] = set()
        for index, item in enumerate(payload):
            skills.append(_parse_skill(index, item, seen))

        by_id = {skill.id: skill for skill in skills}
        for skill in skills:
            if skill.parent_id is not None and skill.parent_id not in by_id:
                raise CatalogError(
                    f"Skill {skill.id} ({skill.name}) points at missing parent {skill.parent_id}."
                )
            if skill.parent_id == skill.id:
                raise CatalogError(f"Skill {skill.id} ({skill.name}) is its own parent.")

        catalog = cls(skills=tuple(skills), by_id=by_id)
        catalog.parent_first()
        return catalog

    def require(self, skill_id: int) -> CatalogSkill:
        try:
            return self.by_id[skill_id]
        except KeyError as exc:
            raise KeyError(skill_id) from exc

    def parent_first(self) -> list[CatalogSkill]:
        """Parents before children, so rows can be inserted without breaking foreign keys."""

        remaining = set(self.by_id)
        ordered: list[CatalogSkill] = []
        while remaining:
            ready = sorted(
                skill_id
                for skill_id in remaining
                if self.by_id[skill_id].parent_id is None
                or self.by_id[skill_id].parent_id not in remaining
            )
            if not ready:
                raise CatalogError("Skill catalog contains a cycle.")
            for skill_id in ready:
                ordered.append(self.by_id[skill_id])
                remaining.remove(skill_id)
        return ordered

    def ancestors(self, skill_id: int) -> tuple[CatalogSkill, ...]:
        """Parent first, then that parent, stopping at a root. Does not include itself."""

        chain: list[CatalogSkill] = []
        seen: set[int] = set()
        current = self.require(skill_id).parent_id
        while current is not None:
            if current in seen:
                raise CatalogError("Skill catalog contains a cycle.")
            seen.add(current)
            skill = self.require(current)
            chain.append(skill)
            current = skill.parent_id
        return tuple(chain)

    def depth(self, skill_id: int) -> int:
        """Zero for a root. One for a child of a root."""

        return len(self.ancestors(skill_id))

    def siblings(self, skill_id: int) -> tuple[CatalogSkill, ...]:
        """Other skills with the same parent. Roots are not siblings of each other."""

        parent_id = self.require(skill_id).parent_id
        if parent_id is None:
            return ()
        return tuple(
            skill for skill in self.skills if skill.parent_id == parent_id and skill.id != skill_id
        )

    def descendants(self, skill_id: int) -> tuple[CatalogSkill, ...]:
        """Children, and their children. Does not include itself."""

        children: dict[int, list[CatalogSkill]] = {}
        for skill in self.skills:
            if skill.parent_id is not None:
                children.setdefault(skill.parent_id, []).append(skill)
        found: list[CatalogSkill] = []
        pending = list(children.get(skill_id, []))
        seen = {skill_id}
        while pending:
            node = pending.pop()
            if node.id in seen:
                continue
            seen.add(node.id)
            found.append(node)
            pending.extend(children.get(node.id, []))
        return tuple(found)


def _parse_skill(index: int, item: object, seen: set[int]) -> CatalogSkill:
    if not isinstance(item, dict) or set(item) != _REQUIRED_KEYS:
        raise CatalogError(f"Skill at index {index} must contain only id, name, and parent_id.")
    skill_id = item["id"]
    name = item["name"]
    parent_id = item["parent_id"]
    if not isinstance(skill_id, int) or isinstance(skill_id, bool):
        raise CatalogError(f"Skill at index {index} has a non-integer id.")
    if skill_id in seen:
        raise CatalogError(f"Skill id {skill_id} is duplicated.")
    if not isinstance(name, str) or not name.strip():
        raise CatalogError(f"Skill {skill_id} has an empty name.")
    if parent_id is not None and (not isinstance(parent_id, int) or isinstance(parent_id, bool)):
        raise CatalogError(f"Skill {skill_id} has a parent_id that is not an integer or null.")
    seen.add(skill_id)
    return CatalogSkill(id=skill_id, name=name, parent_id=parent_id)
