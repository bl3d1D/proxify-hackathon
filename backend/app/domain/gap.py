"""Classify a goal against the skills someone already has.

A skill that another skill needs comes first. A neighboring skill does not
count as the same skill. The sentences here are what the cards show.
"""

import re
from dataclasses import dataclass

from app.domain.skill_graph import CatalogSkill, SkillCatalog

_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2, "expert": 3}
LEVEL_ORDER = ("beginner", "intermediate", "advanced", "expert")
LEVEL_DISPLAY = {
    "beginner": "beginner (junior)",
    "intermediate": "intermediate (mid)",
    "advanced": "advanced (senior)",
    "expert": "expert",
}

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


@dataclass(frozen=True, slots=True)
class UpskillSuggestion:
    skill_id: int | None
    custom_name: str | None
    name: str
    current_proficiency: str
    next_proficiency: str
    target_proficiency: str
    levels_to_expert: int
    has_active_goal: bool
    reason: str


def check_upskill_opportunities(
    catalog: SkillCatalog,
    held: tuple[HeldSkill, ...],
    active_targets: tuple[GoalTarget, ...] = (),
) -> tuple[UpskillSuggestion, ...]:
    """Identify held skills below expert that could benefit from upskilling."""

    best_held: dict[tuple[str, int | str], tuple[HeldSkill, str]] = {}
    for skill in held:
        if skill.skill_id is not None:
            key: tuple[str, int | str] = ("catalog", skill.skill_id)
            name = catalog.require(skill.skill_id).name
        else:
            cleaned = (skill.custom_name or "").strip()
            if not cleaned:
                continue
            key = ("custom", cleaned.casefold())
            name = cleaned
        existing = best_held.get(key)
        if existing is None or _RANK[skill.proficiency] > _RANK[existing[0].proficiency]:
            best_held[key] = (skill, name)

    best_targets: dict[tuple[str, int | str], int] = {}
    for target in active_targets:
        if target.skill_id is not None:
            tkey: tuple[str, int | str] = ("catalog", target.skill_id)
        else:
            cleaned = (target.custom_name or "").strip()
            if not cleaned:
                continue
            tkey = ("custom", cleaned.casefold())
        rank = _RANK[target.required_proficiency]
        if tkey not in best_targets or rank > best_targets[tkey]:
            best_targets[tkey] = rank

    suggestions: list[UpskillSuggestion] = []
    for key, (skill, name) in best_held.items():
        current_rank = _RANK[skill.proficiency]
        if current_rank >= _RANK["expert"]:
            continue
        next_level = LEVEL_ORDER[current_rank + 1]
        levels_to_expert = _RANK["expert"] - current_rank
        target_rank = best_targets.get(key)
        has_active_goal = target_rank is not None and target_rank > current_rank
        current_label = LEVEL_DISPLAY[skill.proficiency]
        next_label = LEVEL_DISPLAY[next_level]
        if next_level == "expert":
            reason = (
                f"You use {name} at an {current_label} level. "
                "Upskill to expert to master architecture, performance, and edge cases."
            )
        else:
            article = "an" if current_label[:1].lower() in "aeiou" else "a"
            reason = (
                f"You use {name} at {article} {current_label} level. "
                f"Upskill toward {next_label} or expert to deepen what you already use."
            )
        suggestions.append(
            UpskillSuggestion(
                skill_id=skill.skill_id,
                custom_name=None if skill.skill_id is not None else name,
                name=name,
                current_proficiency=skill.proficiency,
                next_proficiency=next_level,
                target_proficiency="expert",
                levels_to_expert=levels_to_expert,
                has_active_goal=has_active_goal,
                reason=reason,
            )
        )

    suggestions.sort(key=lambda item: (-item.levels_to_expert, item.name.casefold()))
    return tuple(suggestions)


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
        reason = (
            f"You already know {target.name} at {_level(held_level)}. "
            "That is enough for this goal."
        )
        return SKIP, None, reason, held_level
    if held_level is not None:
        reason = (
            f"You know {target.name} at {_level(held_level)}. "
            f"This goal needs {_level(required)}, so practice it until you reach that level."
        )
        return REFRESH, None, reason, held_level

    ancestors = catalog.ancestors(target.id)
    held_ancestors = [skill for skill in ancestors if skill.id in held_levels]
    if held_ancestors:
        nearest = held_ancestors[0]
        hops = ancestors.index(nearest) + 1
        if hops == 1:
            reason = f"You already know {nearest.name}. Learn {target.name} next."
        else:
            reason = (
                f"You already know {nearest.name}. "
                f"Learn the skills between {nearest.name} and {target.name} first."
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
        reason = (
            f"You know {sibling.name}. That does not cover {target.name}, "
            f"so learn {target.name} too."
        )
        return PARTIAL, None, reason, None
    if held_descendants:
        child = held_descendants[0]
        reason = (
            f"You know {child.name}. Learn {target.name} first, "
            f"because {child.name} comes after it."
        )
        return PARTIAL, None, reason, None

    related = _related_held(catalog, held_levels, target)
    if related is not None:
        held_skill, shared = related
        reason = (
            f"You know {held_skill.name}. {target.name} also uses {shared.name}, "
            f"and it is still a different skill, so learn {target.name} too."
        )
        return RELATED, None, reason, None

    sample = _sample_held(catalog, held_levels)
    if sample is None:
        reason = f"Start {target.name} from the beginning."
    else:
        reason = (
            f"{sample.name} does not prepare you for {target.name}. "
            f"Start {target.name} from the beginning."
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
    reason = f"Learn {ancestor.name} before you learn {child.name}."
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
                f"You already know {name} at {_level(held_level)}. "
                "That is enough for this goal."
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
                f"You know {name} at {_level(held_level)}. "
                f"This goal needs {_level(required)}, so practice it until you reach that level."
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
        reason=f"Learn {name} from the beginning.",
        required_proficiency=required,
    )


def _custom_key(name: str | None) -> str:
    return (name or "").strip().casefold()


def _level(name: str) -> str:
    article = "an" if name[:1].lower() in "aeiou" else "a"
    return f"{article} {name} level"


_PARENT = re.compile(
    r"^(.+) is the parent of (.+), and it is not "
    r"(?:on the profile|in the stack you already have)\.$"
)
_NO_SHARED = re.compile(r"^(.+) and (.+) do not share a parent in the catalog\.$")
_NO_LEAD = re.compile(r"^(.+) does not lead to (.+), so start \2 from the beginning\.$")
_ANCESTOR = re.compile(
    r"^(.+) and (.+) share .+ as an ancestor\. "
    r"They are not the same skill, and \2 is still missing\.$"
)
_ADDED = re.compile(r"^You added (.+) to this gap\.$")
_NO_PROFILE = re.compile(r"^(.+) does not share a parent with any skill on the profile\.$")
_CHILDREN = re.compile(r"^(.+) and (.+) are both children of .+\.")
_NEXT_THING = re.compile(r"^You already know (.+)\. (.+) is the next thing to learn\.$")
_GO_THROUGH = re.compile(r"^To learn (.+), go through (.+) first\.$")


def rewrite_reason(reason: str) -> str:
    """Turn an older card sentence into the current wording.

    Saved goals keep the sentence from the day they were created. The cards
    read that sentence, so this maps the old graph wording onto the same fact.
    """

    if match := _PARENT.match(reason):
        earlier, later = match.group(1), match.group(2)
        return f"Learn {earlier} before you learn {later}."
    if match := _NO_SHARED.match(reason):
        known, target = match.group(1), match.group(2)
        return f"{known} does not prepare you for {target}. Start {target} from the beginning."
    if match := _NO_LEAD.match(reason):
        known, target = match.group(1), match.group(2)
        return f"{known} does not prepare you for {target}. Start {target} from the beginning."
    if match := _ANCESTOR.match(reason):
        known, target = match.group(1), match.group(2)
        return f"You know {known}. {target} is a different skill, so learn {target} too."
    if match := _ADDED.match(reason):
        return f"You added {match.group(1)} to this goal."
    if match := _NO_PROFILE.match(reason):
        return f"Start {match.group(1)} from the beginning."
    if match := _CHILDREN.match(reason):
        known, target = match.group(1), match.group(2)
        return f"You know {known}. That does not cover {target}, so learn {target} too."
    if match := _NEXT_THING.match(reason):
        known, target = match.group(1), match.group(2)
        return f"You already know {known}. Learn {target} next."
    if match := _GO_THROUGH.match(reason):
        later, earlier = match.group(1), match.group(2)
        return f"Learn {earlier} before you learn {later}."
    return reason
