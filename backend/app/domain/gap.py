"""Classify a goal against a profile using only catalog parent links.

A parent is a prerequisite of its child. A sibling is not. Sharing an ancestor
is not the same skill. Levels live on the profile and the goal, not in the file.
"""

from dataclasses import dataclass

from app.domain.skill_graph import CatalogSkill, SkillCatalog

_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2, "expert": 3}

SKIP = "skip"
REFRESH = "refresh"
DIRECT = "direct_foundation"
PARTIAL = "partial"
RELATED = "related"
UNRELATED = "unrelated"
PREREQUISITE = "prerequisite"
ADDED = "added"

BUCKET_MISSING = "missing"
BUCKET_TRANSFERABLE = "transferable"
BUCKET_REFRESH = "refresh"
BUCKET_SKIP = "skip"
BUCKET_UNRELATED = "unrelated"


@dataclass(frozen=True, slots=True)
class HeldSkill:
    skill_id: int | None
    custom_name: str | None
    proficiency: str


@dataclass(frozen=True, slots=True)
class GoalTarget:
    skill_id: int | None
    custom_name: str | None
    required_proficiency: str


@dataclass(frozen=True, slots=True)
class GapEntry:
    skill_id: int | None
    custom_name: str | None
    name: str
    transfer: str
    bucket: str
    reason: str
    hops: int | None = None
    required_proficiency: str | None = None
    held_proficiency: str | None = None
    origin: str = "graph"


def analyze(
    catalog: SkillCatalog,
    held: tuple[HeldSkill, ...],
    targets: tuple[GoalTarget, ...],
) -> tuple[GapEntry, ...]:
    """Missing prerequisites first (root before child), then each unmet target."""

    held_levels = {
        skill.skill_id: skill.proficiency for skill in held if skill.skill_id is not None
    }
    held_custom = {
        _custom_key(skill.custom_name): skill.proficiency
        for skill in held
        if skill.custom_name is not None
    }
    target_ids = {target.skill_id for target in targets if target.skill_id is not None}
    entries: list[GapEntry] = []
    seen_prereq: set[int] = set()

    for target in targets:
        if target.skill_id is None:
            entries.append(_custom_entry(target, held_custom))
            continue
        skill = catalog.require(target.skill_id)
        transfer, hops, reason, held_level = _classify(catalog, held_levels, skill, target)
        if transfer == SKIP:
            bucket = BUCKET_SKIP
        elif transfer == REFRESH:
            bucket = BUCKET_REFRESH
        elif transfer == UNRELATED:
            bucket = BUCKET_MISSING
        else:
            bucket = BUCKET_MISSING
        for ancestor in reversed(catalog.ancestors(skill.id)):
            if ancestor.id in held_levels or ancestor.id in target_ids:
                continue
            if ancestor.id in seen_prereq:
                continue
            seen_prereq.add(ancestor.id)
            entries.append(_prerequisite(catalog, skill.id, ancestor))
        entries.append(
            GapEntry(
                skill_id=skill.id,
                custom_name=None,
                name=skill.name,
                transfer=transfer,
                bucket=bucket,
                reason=reason,
                hops=hops,
                required_proficiency=target.required_proficiency,
                held_proficiency=held_level,
            )
        )
    return tuple(entries)


def _classify(
    catalog: SkillCatalog,
    held_levels: dict[int, str],
    target: CatalogSkill,
    goal: GoalTarget,
) -> tuple[str, int | None, str, str | None]:
    held_level = held_levels.get(target.id)
    required = goal.required_proficiency
    if held_level is not None and _RANK[held_level] >= _RANK[required]:
        reason = f"You already know {target.name} at {held_level}, which is enough for this goal."
        return SKIP, None, reason, held_level
    if held_level is not None:
        reason = (
            f"You know {target.name} at {held_level}. "
            f"This goal needs {required}, so spend time getting stronger at it."
        )
        return REFRESH, None, reason, held_level

    ancestors = catalog.ancestors(target.id)
    held_ancestors = [skill for skill in ancestors if skill.id in held_levels]
    if held_ancestors:
        nearest = held_ancestors[0]
        hops = ancestors.index(nearest) + 1
        if hops == 1:
            reason = f"You already know {nearest.name}. {target.name} is the next thing to learn."
        else:
            reason = (
                f"You already know {nearest.name}. {target.name} is still {hops} steps ahead, "
                "so learn the steps between them first."
            )
        return DIRECT, hops, reason, None

    sibling_ids = {skill.id for skill in catalog.siblings(target.id)}
    descendant_ids = {skill.id for skill in catalog.descendants(target.id)}
    held_sibling_ids = sorted(sibling_ids & held_levels.keys())
    held_descendant_ids = sorted(descendant_ids & held_levels.keys())
    held_siblings = [catalog.require(skill_id) for skill_id in held_sibling_ids]
    held_descendants = [catalog.require(skill_id) for skill_id in held_descendant_ids]
    if held_siblings:
        sibling = held_siblings[0]
        parent = catalog.require(target.parent_id) if target.parent_id is not None else None
        parent_name = parent.name if parent is not None else "the same foundation"
        reason = (
            f"You know {sibling.name}, and {target.name} also builds on {parent_name}. "
            f"Knowing {sibling.name} does not teach {target.name}, so learn {target.name} itself."
        )
        return PARTIAL, None, reason, None
    if held_descendants:
        child = held_descendants[0]
        reason = (
            f"You know {child.name}, which comes after {target.name}. "
            f"That does not cover {target.name}, so learn {target.name} first."
        )
        return PARTIAL, None, reason, None

    related = _related_held(catalog, held_levels, target)
    if related is not None:
        held_skill, shared = related
        reason = (
            f"You know {held_skill.name}, and {target.name} also builds on {shared.name}. "
            f"They are not the same skill, so learn {target.name} itself."
        )
        return RELATED, None, reason, None

    sample = _sample_held(catalog, held_levels)
    if sample is None:
        reason = (
            f"Nothing you already know leads to {target.name}, "
            f"so start {target.name} from the beginning."
        )
    else:
        reason = (
            f"{sample.name} does not lead to {target.name}, "
            f"so start {target.name} from the beginning."
        )
    return UNRELATED, None, reason, None


def _related_held(
    catalog: SkillCatalog,
    held_levels: dict[int, str],
    target: CatalogSkill,
) -> tuple[CatalogSkill, CatalogSkill] | None:
    target_ancestors = {skill.id for skill in catalog.ancestors(target.id)}
    best: tuple[CatalogSkill, CatalogSkill] | None = None
    best_depth = -1
    for skill_id in sorted(held_levels):
        shared = [skill for skill in catalog.ancestors(skill_id) if skill.id in target_ancestors]
        if not shared:
            continue
        deepest = max(shared, key=lambda skill: catalog.depth(skill.id))
        depth = catalog.depth(deepest.id)
        if depth > best_depth:
            best = (catalog.require(skill_id), deepest)
            best_depth = depth
    return best


def _sample_held(catalog: SkillCatalog, held_levels: dict[int, str]) -> CatalogSkill | None:
    if not held_levels:
        return None
    return catalog.require(min(held_levels))


def _prerequisite(catalog: SkillCatalog, target_id: int, ancestor: CatalogSkill) -> GapEntry:
    chain = catalog.ancestors(target_id)
    index = chain.index(ancestor)
    child = catalog.require(target_id) if index == 0 else chain[index - 1]
    reason = f"To learn {child.name}, go through {ancestor.name} first."
    return GapEntry(
        skill_id=ancestor.id,
        custom_name=None,
        name=ancestor.name,
        transfer=PREREQUISITE,
        bucket=BUCKET_MISSING,
        reason=reason,
    )


def _custom_entry(target: GoalTarget, held_custom: dict[str, str]) -> GapEntry:
    name = target.custom_name or "Custom skill"
    held_level = held_custom.get(_custom_key(name))
    required = target.required_proficiency
    if held_level is not None and _RANK[held_level] >= _RANK[required]:
        return GapEntry(
            skill_id=None,
            custom_name=name,
            name=name,
            transfer=SKIP,
            bucket=BUCKET_SKIP,
            reason=(
                f"You already know {name} at {held_level}, which is enough for this goal. "
                "It is not a listed skill, so there is no earlier step."
            ),
            required_proficiency=required,
            held_proficiency=held_level,
        )
    if held_level is not None:
        return GapEntry(
            skill_id=None,
            custom_name=name,
            name=name,
            transfer=REFRESH,
            bucket=BUCKET_REFRESH,
            reason=(
                f"You know {name} at {held_level}. This goal needs {required}. "
                "It is not a listed skill, so there is no earlier step."
            ),
            required_proficiency=required,
            held_proficiency=held_level,
        )
    return GapEntry(
        skill_id=None,
        custom_name=name,
        name=name,
        transfer=UNRELATED,
        bucket=BUCKET_MISSING,
        reason=f"{name} is not a listed skill, so there is no earlier step. Learn it on its own.",
        required_proficiency=required,
    )


def _custom_key(name: str | None) -> str:
    return (name or "").strip().casefold()
