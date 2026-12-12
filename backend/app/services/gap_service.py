"""Goals and the deterministic gap.

The classification lives in ``app.domain.gap``. This service stores each goal
with the stack it started from. That start is what the gap is classified
against. A goal saved before starting stacks existed still uses the profile.
"""

import json
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import (
    GapAnalysisNotFound,
    GapSkillNotListed,
    GoalNotFound,
    GoalSkillInvalid,
    ProfileNotFound,
    UnknownCatalogSkill,
)
from app.domain.gap import (
    BUCKET_MISSING,
    BUCKET_REFRESH,
    BUCKET_SKIP,
    DIRECT,
    PARTIAL,
    RELATED,
    UNRELATED,
    GapEntry,
    GoalTarget,
    HeldSkill,
    analyze,
    check_upskill_opportunities,
    rewrite_reason,
)
from app.domain.role_skills import derive_skills_from_title
from app.domain.skill_graph import SkillCatalog
from app.models.goal import GapAnalysis, Goal, GoalSkill
from app.models.profile import Profile
from app.repositories.goal_repository import GoalRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.goal import (
    GapAnalysisRead,
    GapItemRead,
    GoalCreate,
    GoalKind,
    GoalRead,
    GoalSkillRead,
    GoalSkillWrite,
    StartingSkillRead,
    StartingSkillWrite,
    StoredGap,
    StoredGapItem,
    UpskillCheckRead,
    UpskillSuggestionRead,
)
from app.schemas.profile import Proficiency
from app.services.path_service import prune_skill_from_latest_path

_TRANSFERABLE = {DIRECT, PARTIAL, RELATED}


class GapService:
    def __init__(self, session: Session, catalog: SkillCatalog) -> None:
        self._session = session
        self._catalog = catalog
        self._goals = GoalRepository(session)
        self._profiles = ProfileRepository(session)

    def list_goals(self, profile_id: int, user_id: int) -> list[GoalRead]:
        self._owned_profile(profile_id, user_id)
        return [self._goal_read(goal) for goal in self._goals.list_for_profile(profile_id)]

    def create_goal(self, profile_id: int, user_id: int, data: GoalCreate) -> GoalRead:
        self._owned_profile(profile_id, user_id)
        targets = list(data.skills)
        if not targets or data.kind == GoalKind.role:
            existing_ids = {item.skill_id for item in targets if item.skill_id is not None}
            for derived_id in derive_skills_from_title(data.title, self._catalog):
                if derived_id not in existing_ids:
                    existing_ids.add(derived_id)
                    targets.append(
                        GoalSkillWrite(
                            skill_id=derived_id,
                            required_proficiency=Proficiency.beginner,
                        )
                    )
        if not targets and data.kind == GoalKind.role and data.title:
            targets.append(
                GoalSkillWrite(
                    custom_name=data.title,
                    required_proficiency=Proficiency.beginner,
                )
            )
        self._validate_targets(data.kind.value, targets)
        self._validate_names(_from_start(data.starting_skills))
        now = datetime.now(UTC)
        goal = Goal(
            profile_id=profile_id,
            title=data.title,
            kind=data.kind.value,
            description=data.description,
            created_at=now,
            updated_at=now,
        )
        self._goals.add(goal)
        self._replace_role(goal, targets, "target")
        self._replace_role(goal, _from_start(data.starting_skills), "start")
        return self._goal_read(goal)

    def analyze(self, goal_id: int, user_id: int) -> GapAnalysisRead:
        goal, profile = self._owned_goal(goal_id, user_id)
        targets = tuple(
            GoalTarget(
                skill_id=row.skill_id,
                custom_name=row.custom_name,
                required_proficiency=row.required_proficiency,
            )
            for row in goal.skills
            if row.role == "target"
        )
        if not targets:
            raise GoalSkillInvalid("Add at least one skill to the goal.")
        self._validate_targets(goal.kind, _writes(goal))
        held = _held(goal, profile)
        entries = analyze(self._catalog, held, targets)
        stored = StoredGap(items=[_stored(entry) for entry in entries])
        analysis = GapAnalysis(
            goal_id=goal.id,
            source="deterministic",
            document=stored.model_dump_json(),
            created_at=datetime.now(UTC),
        )
        self._goals.add_analysis(analysis)
        return self._present(analysis, goal, profile)

    def latest(self, goal_id: int, user_id: int) -> GapAnalysisRead:
        goal, profile = self._owned_goal(goal_id, user_id)
        analysis = self._goals.latest_analysis(goal.id)
        if analysis is None:
            raise GapAnalysisNotFound()
        return self._present(analysis, goal, profile)

    def remove_gap_skill(self, analysis_id: int, user_id: int, skill_id: int) -> GapAnalysisRead:
        analysis, goal, profile = self._owned_analysis(analysis_id, user_id)
        stored = _load(analysis.document)
        for item in stored.items:
            if item.skill_id == skill_id and item.included:
                item.included = False
                analysis.document = stored.model_dump_json()
                self._session.flush()
                prune_skill_from_latest_path(self._session, goal.id, skill_id=skill_id)
                return self._present(analysis, goal, profile)
        raise GapSkillNotListed()

    def remove_custom_gap_skill(
        self,
        analysis_id: int,
        user_id: int,
        custom_name: str,
    ) -> GapAnalysisRead:
        analysis, goal, profile = self._owned_analysis(analysis_id, user_id)
        target_key = custom_name.strip().casefold()
        stored = _load(analysis.document)
        for item in stored.items:
            if (
                item.skill_id is None
                and (item.custom_name or item.name).strip().casefold() == target_key
                and item.included
            ):
                item.included = False
                analysis.document = stored.model_dump_json()
                self._session.flush()
                prune_skill_from_latest_path(
                    self._session, goal.id, custom_name=item.custom_name or item.name
                )
                return self._present(analysis, goal, profile)
        raise GapSkillNotListed()

    def upskill_check(self, profile_id: int, user_id: int) -> UpskillCheckRead:
        profile = self._owned_profile(profile_id, user_id)
        goals = self._goals.list_for_profile(profile_id)
        held: list[HeldSkill] = [
            HeldSkill(
                skill_id=row.skill_id,
                custom_name=row.custom_name,
                proficiency=row.proficiency,
            )
            for row in profile.skills
        ]
        targets: list[GoalTarget] = []
        for goal in goals:
            for row in goal.skills:
                if row.role == "start":
                    held.append(
                        HeldSkill(
                            skill_id=row.skill_id,
                            custom_name=row.custom_name,
                            proficiency=row.required_proficiency,
                        )
                    )
                else:
                    targets.append(
                        GoalTarget(
                            skill_id=row.skill_id,
                            custom_name=row.custom_name,
                            required_proficiency=row.required_proficiency,
                        )
                    )
        unique_keys = {
            ("catalog", item.skill_id)
            if item.skill_id is not None
            else ("custom", (item.custom_name or "").strip().casefold())
            for item in held
            if item.skill_id is not None or (item.custom_name or "").strip()
        }
        suggestions = check_upskill_opportunities(self._catalog, tuple(held), tuple(targets))
        return UpskillCheckRead(
            profile_id=profile.id,
            checked_skills=len(unique_keys),
            suggestions=[
                UpskillSuggestionRead(
                    skill_id=item.skill_id,
                    custom_name=item.custom_name,
                    name=item.name,
                    current_proficiency=Proficiency(item.current_proficiency),
                    next_proficiency=Proficiency(item.next_proficiency),
                    target_proficiency=Proficiency(item.target_proficiency),
                    levels_to_expert=item.levels_to_expert,
                    has_active_goal=item.has_active_goal,
                    reason=item.reason,
                )
                for item in suggestions
            ],
        )

    def _owned_profile(self, profile_id: int, user_id: int) -> Profile:
        profile = self._profiles.get(profile_id)
        if profile is None or profile.user_id != user_id:
            raise ProfileNotFound()
        return profile

    def _owned_goal(self, goal_id: int, user_id: int) -> tuple[Goal, Profile]:
        goal = self._goals.get(goal_id)
        if goal is None:
            raise GoalNotFound()
        profile = self._profiles.get(goal.profile_id)
        if profile is None or profile.user_id != user_id:
            raise GoalNotFound()
        return goal, profile

    def _owned_analysis(self, analysis_id: int, user_id: int) -> tuple[GapAnalysis, Goal, Profile]:
        analysis = self._goals.get_analysis(analysis_id)
        if analysis is None:
            raise GapAnalysisNotFound()
        profile = self._profiles.get(analysis.goal.profile_id)
        if profile is None or profile.user_id != user_id:
            raise GapAnalysisNotFound()
        return analysis, analysis.goal, profile

    def _validate_targets(self, kind: str, skills: list[GoalSkillWrite]) -> None:
        if kind == "stack" and (len(skills) != 1 or skills[0].skill_id is None):
            raise GoalSkillInvalid("A new stack is one catalog skill.")
        self._validate_names(skills)

    def _validate_names(self, skills: list[GoalSkillWrite]) -> None:
        catalog_ids = [skill.skill_id for skill in skills if skill.skill_id is not None]
        if len(catalog_ids) != len(set(catalog_ids)):
            raise GoalSkillInvalid("List each catalog skill once.")
        custom_names = [
            skill.custom_name.casefold() for skill in skills if skill.custom_name is not None
        ]
        if len(custom_names) != len(set(custom_names)):
            raise GoalSkillInvalid("List each custom skill once.")
        for skill_id in catalog_ids:
            if skill_id not in self._catalog.by_id:
                raise UnknownCatalogSkill(skill_id)

    def _replace_role(self, goal: Goal, skills: list[GoalSkillWrite], role: str) -> None:
        for row in list(goal.skills):
            if row.role == role:
                goal.skills.remove(row)
        self._session.flush()
        for skill in skills:
            goal.skills.append(
                GoalSkill(
                    skill_id=skill.skill_id,
                    custom_name=skill.custom_name,
                    required_proficiency=skill.required_proficiency.value,
                    role=role,
                )
            )
        self._session.flush()

    def _goal_read(self, goal: Goal) -> GoalRead:
        skills: list[GoalSkillRead] = []
        starting: list[StartingSkillRead] = []
        for row in goal.skills:
            if row.skill_id is not None:
                name = self._catalog.require(row.skill_id).name
                custom_name = None
            else:
                name = row.custom_name or ""
                custom_name = row.custom_name
            if row.role == "start":
                starting.append(
                    StartingSkillRead(
                        skill_id=row.skill_id,
                        name=name,
                        custom_name=custom_name,
                        proficiency=Proficiency(row.required_proficiency),
                    )
                )
                continue
            skills.append(
                GoalSkillRead(
                    skill_id=row.skill_id,
                    name=name,
                    custom_name=custom_name,
                    required_proficiency=Proficiency(row.required_proficiency),
                )
            )
        return GoalRead(
            id=goal.id,
            profile_id=goal.profile_id,
            title=goal.title,
            kind=GoalKind(goal.kind),
            description=goal.description,
            skills=skills,
            starting_skills=starting,
        )

    def _present(self, analysis: GapAnalysis, goal: Goal, profile: Profile) -> GapAnalysisRead:
        stored = _load(analysis.document)
        visible = [item for item in stored.items if item.included]
        created = _aware(analysis.created_at)
        fresh = created >= _aware(goal.updated_at)
        if not any(row.role == "start" for row in goal.skills):
            fresh = fresh and created >= _aware(profile.updated_at)
        return GapAnalysisRead(
            id=analysis.id,
            goal_id=analysis.goal_id,
            source=analysis.source,
            fresh=fresh,
            missing=[_view(item) for item in visible if item.bucket == BUCKET_MISSING],
            transferable=[_view(item) for item in visible if item.transfer in _TRANSFERABLE],
            refresh=[_view(item) for item in visible if item.bucket == BUCKET_REFRESH],
            skip=[_view(item) for item in visible if item.bucket == BUCKET_SKIP],
            unrelated=[_view(item) for item in visible if item.transfer == UNRELATED],
        )


def _writes(goal: Goal) -> list[GoalSkillWrite]:
    return [
        GoalSkillWrite(
            skill_id=row.skill_id,
            custom_name=row.custom_name,
            required_proficiency=Proficiency(row.required_proficiency),
        )
        for row in goal.skills
        if row.role == "target"
    ]


def _from_start(skills: list[StartingSkillWrite]) -> list[GoalSkillWrite]:
    return [
        GoalSkillWrite(
            skill_id=skill.skill_id,
            custom_name=skill.custom_name,
            required_proficiency=skill.proficiency,
        )
        for skill in skills
    ]


def _held(goal: Goal, profile: Profile) -> tuple[HeldSkill, ...]:
    starts = [row for row in goal.skills if row.role == "start"]
    if starts:
        return tuple(
            HeldSkill(
                skill_id=row.skill_id,
                custom_name=row.custom_name,
                proficiency=row.required_proficiency,
            )
            for row in starts
        )
    return tuple(
        HeldSkill(
            skill_id=row.skill_id,
            custom_name=row.custom_name,
            proficiency=row.proficiency,
        )
        for row in profile.skills
    )


def _stored(entry: GapEntry) -> StoredGapItem:
    return StoredGapItem(
        skill_id=entry.skill_id,
        custom_name=entry.custom_name,
        name=entry.name,
        transfer=entry.transfer,
        bucket=entry.bucket,
        reason=entry.reason,
        hops=entry.hops,
        required_proficiency=entry.required_proficiency,
        held_proficiency=entry.held_proficiency,
        origin=entry.origin,
        included=True,
    )


def _view(item: StoredGapItem) -> GapItemRead:
    return GapItemRead(
        skill_id=item.skill_id,
        custom_name=item.custom_name,
        name=item.name,
        transfer=item.transfer,
        reason=rewrite_reason(item.reason),
        hops=item.hops,
        required_proficiency=item.required_proficiency,
        held_proficiency=item.held_proficiency,
        origin=item.origin,
    )


def _load(document: str) -> StoredGap:
    return StoredGap.model_validate(json.loads(document))


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
