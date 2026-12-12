"""Deterministic duration and week packing.

A step takes a fixed number of minutes from its transfer class. Weeks are
buckets of ``weekly_minutes``. A step that fits starts in the current week.
A step that does not fit starts the next week. A step longer than a week
uses as many full weeks as it needs. Completed steps are not passed in, so
a new budget or a missed day only moves what is left.
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

from app.domain.gap import BUCKET_MISSING, BUCKET_REFRESH, PREREQUISITE, REFRESH

_LEVEL_MINUTES = {
    "beginner": 90,
    "intermediate": 150,
    "advanced": 210,
    "expert": 270,
}
_LEVEL_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2, "expert": 3}


class PathOrderError(Exception):
    """A child step was placed before the parent skill it depends on."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(name)


@dataclass(frozen=True, slots=True)
class StepDraft:
    skill_id: int | None
    custom_name: str | None
    name: str
    transfer: str
    bucket: str
    reason: str
    required_proficiency: str | None
    included: bool
    held_proficiency: str | None = None


def estimate_minutes(
    transfer: str,
    required: str | None,
    held: str | None = None,
) -> int:
    if transfer == PREREQUISITE:
        return _LEVEL_MINUTES["beginner"]
    level = _LEVEL_MINUTES.get(required or "beginner", _LEVEL_MINUTES["beginner"])
    if transfer == REFRESH:
        if held is not None and held in _LEVEL_RANK:
            jump = max(1, _LEVEL_RANK.get(required or "beginner", 0) - _LEVEL_RANK[held])
            return {1: 90, 2: 150, 3: 210}.get(jump, 210)
        return max(30, level // 2)
    return level


def selected_steps(items: list[StepDraft]) -> list[StepDraft]:
    """Included missing and refresh items, in the order the gap stored them."""

    return [
        item for item in items if item.included and item.bucket in {BUCKET_MISSING, BUCKET_REFRESH}
    ]


def prerequisite_indexes(
    steps: list[StepDraft],
    parents: dict[int, int | None],
) -> list[tuple[int, int]]:
    """Direct parent links where that parent is also a step.

    The result is ``(earlier_index, later_index)``. A sibling shares a parent
    and is not linked. A child placed before its parent is rejected.
    """

    by_skill: dict[int, int] = {}
    for index, step in enumerate(steps):
        if step.skill_id is not None:
            by_skill[step.skill_id] = index
    edges: list[tuple[int, int]] = []
    for index, step in enumerate(steps):
        if step.skill_id is None:
            continue
        parent_id = parents.get(step.skill_id)
        if parent_id is None or parent_id not in by_skill:
            continue
        earlier = by_skill[parent_id]
        if earlier > index:
            raise PathOrderError(step.name)
        if earlier < index:
            edges.append((earlier, index))
    return edges


def pack(minutes: list[int], weekly: int, start: date) -> list[date]:
    """Start date of each step, packing into weeks that begin on ``start``."""

    if weekly < 1:
        raise ValueError("weekly minutes must be positive")
    dates: list[date] = []
    week_start = start
    used = 0
    for amount in minutes:
        if amount > weekly:
            if used > 0:
                week_start = week_start + timedelta(days=7)
                used = 0
            dates.append(week_start)
            span = math.ceil(amount / weekly)
            week_start = week_start + timedelta(days=7 * span)
            used = 0
            continue
        if used > 0 and used + amount > weekly:
            week_start = week_start + timedelta(days=7)
            used = 0
        dates.append(week_start)
        used += amount
    return dates


def shifted_start(as_of: date, missed_days: int) -> date:
    return as_of + timedelta(days=missed_days)
