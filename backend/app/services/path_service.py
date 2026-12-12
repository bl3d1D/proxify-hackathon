"""Build and update a learning path for one goal.

The steps come from that goal's latest gap. A later goal does not change an
earlier path. When an agent is configured, steps are enriched with objectives
and exercises and fall back deterministically if the model is unavailable.
"""

import json
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import (
    GapAnalysisNotFound,
    GoalNotFound,
    GoalSkillInvalid,
    LessonInvalid,
    LessonLocked,
    PathEmpty,
    PathFinished,
    PathNotFound,
    PathOrderInvalid,
    PrerequisiteOpen,
    StepClosed,
    StepNotFound,
    UnknownCatalogSkill,
)
from app.domain.gap import rewrite_reason
from app.domain.lessons import LESSON_COUNT, Lesson, build_lessons
from app.domain.path import (
    PathOrderError,
    StepDraft,
    estimate_minutes,
    pack,
    prerequisite_indexes,
    selected_steps,
    shifted_start,
)
from app.domain.skill_graph import SkillCatalog
from app.models.goal import Goal
from app.models.path import LearningPath, LearningStep, LessonProgress, ProgressEvent
from app.models.profile import Profile, ProfileSkill
from app.repositories.goal_repository import GoalRepository
from app.repositories.lesson_repository import LessonRepository
from app.repositories.path_repository import PathRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.goal import StoredGap
from app.schemas.path import (
    CareerChatRequest,
    CareerChatResponse,
    CoachRequest,
    CoachResponse,
    EventRead,
    LessonAnswers,
    LessonRead,
    LessonResult,
    LessonsRead,
    PathRead,
    PathStepAdd,
    ProgressRead,
    QuestionRead,
    Reschedule,
    StepRead,
)
from app.services.agent_service import AgentService

NOT_STARTED = "not_started"
IN_PROGRESS = "in_progress"
COMPLETED = "completed"
_PROFICIENCY_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3, "expert": 4}


class PathService:
    def __init__(
        self,
        session: Session,
        catalog: SkillCatalog,
        agent: AgentService | None = None,
    ) -> None:
        self._session = session
        self._catalog = catalog
        self._agent = agent
        self._goals = GoalRepository(session)
        self._profiles = ProfileRepository(session)
        self._paths = PathRepository(session)
        self._lessons = LessonRepository(session)

    def create(
        self,
        goal_id: int,
        user_id: int,
        *,
        simulate_failure: bool = False,
    ) -> PathRead:
        goal, profile = self._owned_goal(goal_id, user_id)
        analysis = self._goals.latest_analysis(goal_id)
        if analysis is None:
            raise GapAnalysisNotFound()
        stored = StoredGap.model_validate(json.loads(analysis.document))
        drafts = selected_steps(
            [
                StepDraft(
                    skill_id=item.skill_id,
                    custom_name=item.custom_name,
                    name=item.name,
                    transfer=item.transfer,
                    bucket=item.bucket,
                    reason=rewrite_reason(item.reason),
                    required_proficiency=item.required_proficiency,
                    included=item.included,
                    held_proficiency=item.held_proficiency,
                )
                for item in stored.items
            ]
        )
        if not drafts:
            raise PathEmpty()
        parents = {
            draft.skill_id: self._catalog.require(draft.skill_id).parent_id
            for draft in drafts
            if draft.skill_id is not None
        }
        try:
            edges = prerequisite_indexes(drafts, parents)
        except PathOrderError as exc:
            raise PathOrderInvalid(exc.name) from exc

        minutes = [
            estimate_minutes(draft.transfer, draft.required_proficiency, draft.held_proficiency)
            for draft in drafts
        ]
        anchor = datetime.now(UTC).date()
        dates = pack(minutes, profile.weekly_minutes, anchor)
        now = datetime.now(UTC)
        starting_names = self._starting_names(goal, profile)
        if self._agent is not None:
            enrichment = self._agent.enrich_path(
                goal_title=goal.title,
                goal_kind=goal.kind,
                goal_description=goal.description,
                starting_skills=starting_names,
                drafts=drafts,
                parents=parents,
                simulate_failure=simulate_failure,
            )
            ai_status = enrichment.ai_status
            fallback_reason = enrichment.fallback_reason
            critic_document = enrichment.critic_document
            step_enrichments = enrichment.steps
        else:
            ai_status = "not_requested"
            fallback_reason = ""
            critic_document = ""
            step_enrichments = None

        path = LearningPath(
            goal_id=goal_id,
            analysis_id=analysis.id,
            version=self._paths.next_version(goal_id),
            total_estimated_minutes=sum(minutes),
            weekly_minutes=profile.weekly_minutes,
            anchor_date=anchor,
            ai_status=ai_status,
            fallback_reason=fallback_reason,
            critic_document=critic_document,
            created_at=now,
        )
        steps = [
            LearningStep(
                skill_id=draft.skill_id,
                custom_name=draft.custom_name if draft.skill_id is None else None,
                title=draft.name,
                description=rewrite_reason(draft.reason),
                objectives=(
                    json.dumps(step_enrichments[index].objectives)
                    if step_enrichments is not None
                    else ""
                ),
                estimated_minutes=amount,
                priority=index + 1,
                exercise=(
                    step_enrichments[index].exercise if step_enrichments is not None else ""
                ),
                completion_criteria=(
                    f"Mark this done when you can use {draft.name} for the work this goal asks for."
                ),
                reason=rewrite_reason(draft.reason),
                transfer=draft.transfer,
                status=NOT_STARTED,
                position=index + 1,
                scheduled_start=dates[index],
                completed_at=None,
            )
            for index, (draft, amount) in enumerate(zip(drafts, minutes, strict=True))
        ]
        path.steps = steps
        self._paths.add(path)
        for earlier, later in edges:
            self._paths.add_edge(steps[later].id, steps[earlier].id)
        return self._read(path)

    def latest(self, goal_id: int, user_id: int) -> PathRead:
        self._owned_goal(goal_id, user_id)
        path = self._paths.latest(goal_id)
        if path is None:
            raise PathNotFound()
        return self._read(path)

    def get(self, path_id: int, user_id: int) -> PathRead:
        path = self._owned_path(path_id, user_id)
        return self._read(path)

    def start(self, step_id: int, user_id: int) -> StepRead:
        step = self._owned_step(step_id, user_id)
        if step.status == COMPLETED:
            raise StepClosed("This step is already done.")
        if step.status == IN_PROGRESS:
            raise StepClosed("This step is already started.")
        self._require_prerequisites(step)
        previous = step.status
        step.status = IN_PROGRESS
        self._event(step, previous, IN_PROGRESS, f"Started {step.title}.")
        return self._step_read(step, self._prerequisite_ids(step))

    def lessons(self, step_id: int, user_id: int) -> LessonsRead:
        step = self._open_for_lessons(step_id, user_id)
        return self._lessons_read(step)

    def answer(
        self,
        step_id: int,
        lesson_number: int,
        user_id: int,
        body: LessonAnswers,
    ) -> LessonResult:
        step = self._open_for_lessons(step_id, user_id)
        lessons = self._built(step)
        if lesson_number < 1 or lesson_number > len(lessons):
            raise LessonInvalid("That lesson is not on this skill.")
        learned = self._learned_numbers(step)
        if lesson_number in learned or step.status == COMPLETED:
            return self._lesson_result(step, learned=True, wrong=[])
        if lesson_number > 1 and (lesson_number - 1) not in learned:
            raise LessonLocked()
        lesson = lessons[lesson_number - 1]
        if len(body.choices) != len(lesson.questions):
            raise LessonInvalid("Answer every question on this lesson.")
        wrong = [
            index
            for index, question in enumerate(lesson.questions)
            if body.choices[index] != question.answer
        ]
        if wrong:
            return self._lesson_result(step, learned=False, wrong=wrong)
        self._paths.add_lesson(
            LessonProgress(step_id=step.id, lesson=lesson_number, created_at=datetime.now(UTC))
        )
        self._event(
            step,
            step.status,
            step.status,
            f"Learned lesson {lesson_number} of {step.title}.",
        )
        learned.add(lesson_number)
        if len(learned) == LESSON_COUNT and step.status != COMPLETED:
            previous = step.status
            step.status = COMPLETED
            step.completed_at = datetime.now(UTC)
            self._event(step, previous, COMPLETED, f"Finished {step.title}.")
            self._record_completed_skill(step, user_id)
        return self._lesson_result(step, learned=True, wrong=[])

    def complete(self, step_id: int, user_id: int) -> StepRead:
        step = self._owned_step(step_id, user_id)
        if step.status == COMPLETED:
            raise StepClosed("This step is already done.")
        self._require_prerequisites(step)
        previous = step.status
        step.status = COMPLETED
        step.completed_at = datetime.now(UTC)
        self._event(step, previous, COMPLETED, f"Finished {step.title}.")
        self._record_completed_skill(step, user_id)
        return self._step_read(step, self._prerequisite_ids(step))

    def _record_completed_skill(self, step: LearningStep, user_id: int) -> None:
        profile = self._profiles.get_for_user(user_id)
        if profile is None:
            return
        if step.skill_id is None and not (step.custom_name or "").strip():
            return

        target_level = "beginner"
        goal = self._goals.get(step.path.goal_id)
        if goal is not None:
            for row in goal.skills:
                if row.role != "target":
                    continue
                same_catalog = step.skill_id is not None and row.skill_id == step.skill_id
                same_custom = (
                    step.skill_id is None
                    and row.custom_name is not None
                    and step.custom_name is not None
                    and row.custom_name.casefold() == step.custom_name.casefold()
                )
                if same_catalog or same_custom:
                    target_level = row.required_proficiency or "beginner"
                    break

        existing = (
            self._profiles.find_catalog_skill(profile.id, step.skill_id)
            if step.skill_id is not None
            else self._profiles.find_custom_skill(profile.id, (step.custom_name or "").strip())
        )
        now = datetime.now(UTC)
        if existing is None:
            custom = None if step.skill_id is not None else (step.custom_name or "").strip()
            self._session.add(
                ProfileSkill(
                    profile_id=profile.id,
                    skill_id=step.skill_id,
                    custom_name=custom,
                    proficiency=target_level,
                    years_experience=0.0,
                    created_at=now,
                    updated_at=now,
                )
            )
            self._session.flush()
            return

        if _PROFICIENCY_RANK.get(target_level, 1) > _PROFICIENCY_RANK.get(existing.proficiency, 1):
            existing.proficiency = target_level
            existing.updated_at = now
            self._session.flush()

    def next_step(self, path_id: int, user_id: int) -> StepRead:
        path = self._owned_path(path_id, user_id)
        step = _next(path.steps)
        if step is None:
            raise PathFinished()
        return self._step_read(step, self._prerequisite_ids(step))

    def progress(self, path_id: int, user_id: int) -> ProgressRead:
        path = self._owned_path(path_id, user_id)
        edges = self._paths.edges(path.id)
        by_step = _edges_by_step(edges)
        nxt = _next(path.steps)
        learned, total, percent = self._goal_percent(path)
        return ProgressRead(
            path_id=path.id,
            completed=sum(1 for step in path.steps if step.status == COMPLETED),
            total=len(path.steps),
            lessons_learned=learned,
            lessons_total=total,
            percent=percent,
            next_step=None if nxt is None else self._step_read(nxt, by_step.get(nxt.id, [])),
            events=[
                EventRead(
                    id=event.id,
                    step_id=event.step_id,
                    from_status=event.from_status,
                    to_status=event.to_status,
                    note=event.note,
                    created_at=event.created_at,
                )
                for event in self._paths.events(path.id)
            ],
        )

    def reschedule(self, path_id: int, user_id: int, body: Reschedule) -> PathRead:
        path = self._owned_path(path_id, user_id)
        goal, profile = self._owned_goal(path.goal_id, user_id)
        del goal
        start = shifted_start(body.as_of, body.missed_days)
        remaining = [step for step in path.steps if step.status != COMPLETED]
        if remaining:
            dates = pack([step.estimated_minutes for step in remaining], body.weekly_minutes, start)
            for step, day in zip(remaining, dates, strict=True):
                step.scheduled_start = day
        path.weekly_minutes = body.weekly_minutes
        path.anchor_date = start
        profile.weekly_minutes = body.weekly_minutes
        profile.updated_at = datetime.now(UTC)
        note = _reschedule_note(body.weekly_minutes, body.missed_days)
        target = remaining[0] if remaining else path.steps[-1]
        self._event(target, target.status, target.status, note)
        self._session.flush()
        return self._read(path)

    def add_step(self, path_id: int, user_id: int, body: PathStepAdd) -> PathRead:
        path = self._owned_path(path_id, user_id)
        if body.skill_id is not None:
            if body.skill_id not in self._catalog.by_id:
                raise UnknownCatalogSkill(body.skill_id)
            title = self._catalog.require(body.skill_id).name
            if any(step.skill_id == body.skill_id for step in path.steps):
                raise GoalSkillInvalid(f"{title} is already on this path.")
            custom_name = None
        else:
            title = (body.custom_name or "").strip()
            if any(step.title.casefold() == title.casefold() for step in path.steps):
                raise GoalSkillInvalid(f"{title} is already on this path.")
            custom_name = title

        est_minutes = estimate_minutes("added", "beginner", None)
        next_pos = max((step.position for step in path.steps), default=0) + 1
        new_step = LearningStep(
            path_id=path.id,
            skill_id=body.skill_id,
            custom_name=custom_name,
            title=title,
            description=f"Build working fluency in {title}.",
            objectives="[]",
            exercise="",
            estimated_minutes=est_minutes,
            priority=next_pos,
            completion_criteria=f"Mark this done when you can use {title} confidently.",
            reason=f"Added {title} to this learning path.",
            transfer="added",
            status=NOT_STARTED,
            position=next_pos,
            scheduled_start=path.anchor_date,
            completed_at=None,
        )
        path.steps.append(new_step)
        self._session.flush()
        self._repack_remaining(path)
        self._event(new_step, NOT_STARTED, NOT_STARTED, f"Added {title} to this path.")
        self._session.flush()
        return self._read(path)

    def remove_step(self, path_id: int, step_id: int, user_id: int) -> PathRead:
        path = self._owned_path(path_id, user_id)
        target = next((step for step in path.steps if step.id == step_id), None)
        if target is None:
            raise StepNotFound()
        if target.status == COMPLETED:
            raise StepClosed("Completed steps cannot be removed from the path.")
        if len(path.steps) <= 1:
            raise PathEmpty("A learning path must keep at least one step.")

        removed_title = target.title
        path.steps.remove(target)
        self._paths.delete_step(target)
        for index, step in enumerate(sorted(path.steps, key=lambda item: item.position)):
            step.position = index + 1
        self._repack_remaining(path)
        anchor_step = next((s for s in path.steps if s.status != COMPLETED), path.steps[-1])
        self._event(
            anchor_step,
            anchor_step.status,
            anchor_step.status,
            f"Removed {removed_title} from this path.",
        )
        self._session.flush()
        return self._read(path)

    def _repack_remaining(self, path: LearningPath) -> None:
        ordered = sorted(path.steps, key=lambda s: s.position)
        remaining = [step for step in ordered if step.status != COMPLETED]
        if remaining:
            dates = pack(
                [step.estimated_minutes for step in remaining],
                path.weekly_minutes,
                path.anchor_date,
            )
            for step, day in zip(remaining, dates, strict=True):
                step.scheduled_start = day
        path.total_estimated_minutes = sum(step.estimated_minutes for step in path.steps)

    def _open_for_lessons(self, step_id: int, user_id: int) -> LearningStep:
        step = self._owned_step(step_id, user_id)
        if step.status == COMPLETED:
            return step
        self._require_prerequisites(step)
        if step.status == NOT_STARTED:
            previous = step.status
            step.status = IN_PROGRESS
            self._event(step, previous, IN_PROGRESS, f"Started {step.title}.")
        return step

    def _built(self, step: LearningStep) -> list[Lesson]:
        custom_name = None if step.skill_id is not None else step.custom_name
        stored = self._lessons.get(step.skill_id, custom_name)
        if len(stored) == LESSON_COUNT:
            return stored
        built = build_lessons(step.title, self._foundation(step))
        self._lessons.replace(step.skill_id, custom_name, built)
        return built

    def _foundation(self, step: LearningStep) -> str | None:
        if step.skill_id is None:
            return None
        parent_id = self._catalog.require(step.skill_id).parent_id
        if parent_id is None:
            return None
        return self._catalog.require(parent_id).name

    def _learned_numbers(self, step: LearningStep) -> set[int]:
        if step.status == COMPLETED:
            return set(range(1, LESSON_COUNT + 1))
        return self._paths.learned_lessons(step.id)

    def _lessons_read(self, step: LearningStep) -> LessonsRead:
        learned = self._learned_numbers(step)
        lessons = []
        for lesson in self._built(step):
            is_learned = lesson.number in learned
            previous_ready = lesson.number == 1 or (lesson.number - 1) in learned
            lessons.append(
                LessonRead(
                    number=lesson.number,
                    title=lesson.title,
                    paragraphs=lesson.paragraphs,
                    questions=[
                        QuestionRead(prompt=question.prompt, choices=question.choices)
                        for question in lesson.questions
                    ],
                    learned=is_learned,
                    open=is_learned or previous_ready,
                )
            )
        _, _, percent = self._goal_percent(step.path)
        return LessonsRead(
            step_id=step.id,
            skill=step.title,
            lessons_learned=len(learned),
            lessons_total=LESSON_COUNT,
            goal_percent=percent,
            lessons=lessons,
        )

    def _lesson_result(
        self,
        step: LearningStep,
        *,
        learned: bool,
        wrong: list[int],
    ) -> LessonResult:
        numbers = self._learned_numbers(step)
        _, _, percent = self._goal_percent(step.path)
        return LessonResult(
            learned=learned,
            wrong=wrong,
            lessons_learned=len(numbers),
            lessons_total=LESSON_COUNT,
            goal_percent=percent,
            step_completed=step.status == COMPLETED,
        )

    def _goal_percent(self, path: LearningPath) -> tuple[int, int, int]:
        rows = self._paths.learned_by_step(path.id)
        learned = 0
        for step in path.steps:
            if step.status == COMPLETED:
                learned += LESSON_COUNT
            else:
                learned += len(rows.get(step.id, set()))
        total = len(path.steps) * LESSON_COUNT
        percent = 0 if total == 0 else round(learned * 100 / total)
        return learned, total, percent

    def _owned_goal(self, goal_id: int, user_id: int) -> tuple[Goal, Profile]:
        goal = self._goals.get(goal_id)
        if goal is None:
            raise GoalNotFound()
        profile = self._profiles.get(goal.profile_id)
        if profile is None or profile.user_id != user_id:
            raise GoalNotFound()
        return goal, profile

    def _owned_path(self, path_id: int, user_id: int) -> LearningPath:
        path = self._paths.get(path_id)
        if path is None:
            raise PathNotFound()
        self._owned_goal(path.goal_id, user_id)
        return path

    def _owned_step(self, step_id: int, user_id: int) -> LearningStep:
        step = self._paths.get_step(step_id)
        if step is None:
            raise StepNotFound()
        self._owned_goal(step.path.goal_id, user_id)
        return step

    def _require_prerequisites(self, step: LearningStep) -> None:
        by_id = {item.id: item for item in step.path.steps}
        for prerequisite_id in self._prerequisite_ids(step):
            prerequisite = by_id[prerequisite_id]
            if prerequisite.status != COMPLETED:
                raise PrerequisiteOpen(prerequisite.title)

    def _prerequisite_ids(self, step: LearningStep) -> list[int]:
        return [
            edge.prerequisite_step_id
            for edge in self._paths.edges(step.path_id)
            if edge.step_id == step.id
        ]

    def _event(self, step: LearningStep, previous: str, status: str, note: str) -> None:
        self._paths.add_event(
            ProgressEvent(
                step_id=step.id,
                from_status=previous,
                to_status=status,
                note=note,
                created_at=datetime.now(UTC),
            )
        )

    def coach(self, step_id: int, user_id: int, body: CoachRequest) -> CoachResponse:
        step = self._owned_step(step_id, user_id)
        goal, profile = self._owned_goal(step.path.goal_id, user_id)
        lesson_title: str | None = None
        if body.lesson_number is not None:
            lessons = self._built(step)
            if 1 <= body.lesson_number <= len(lessons):
                lesson_title = lessons[body.lesson_number - 1].title
        objectives = _parse_objectives(step.objectives)
        if self._agent is None:
            return CoachResponse(
                answer=f"Focus on {step.title}: {rewrite_reason(step.reason)}",
                source="fallback",
                model="deterministic",
                fallback_reason="Agent service is not configured.",
            )
        reply = self._agent.coach(
            skill_name=step.title,
            starting_skills=self._starting_names(goal, profile),
            goal_title=goal.title,
            step_reason=rewrite_reason(step.reason),
            objectives=objectives,
            exercise=step.exercise,
            lesson_title=lesson_title,
            question=body.question.strip(),
            simulate_failure=body.simulate_failure,
        )
        return CoachResponse(
            answer=reply.answer,
            source=reply.source,
            model=reply.model,
            fallback_reason=reply.fallback_reason,
        )

    def career_chat(self, user_id: int, body: CareerChatRequest) -> CareerChatResponse:
        context = self._user_career_context(user_id, body.current_route)
        messages = [
            {"role": msg.role, "content": msg.content.strip()}
            for msg in body.messages
            if msg.content.strip()
        ]
        if self._agent is None:
            return CareerChatResponse(
                reply="Agent service is not configured.",
                source="fallback",
                model="deterministic",
                fallback_reason="Agent service is not configured.",
            )
        reply = self._agent.career_chat(
            user_context=context,
            messages=messages,
            simulate_failure=body.simulate_failure,
        )
        return CareerChatResponse(
            reply=reply.answer,
            source=reply.source,
            model=reply.model,
            fallback_reason=reply.fallback_reason,
        )

    def _user_career_context(self, user_id: int, current_route: str) -> dict:
        profile = self._profiles.get_for_user(user_id)
        if profile is None:
            return {
                "display_name": "",
                "weekly_hours": 0,
                "current_route": current_route,
                "current_skills": [],
                "goals": [],
            }

        current_skills = [
            {
                "name": self._skill_label(row.skill_id, row.custom_name),
                "proficiency": row.proficiency,
                "years_experience": row.years_experience,
            }
            for row in profile.skills
        ]

        goals_data: list[dict] = []
        for goal in self._goals.list_for_profile(profile.id):
            target_skills = [
                {
                    "name": self._skill_label(row.skill_id, row.custom_name),
                    "required_proficiency": row.required_proficiency,
                }
                for row in goal.skills
                if row.role == "target"
            ]
            starting_skills = [
                {
                    "name": self._skill_label(row.skill_id, row.custom_name),
                    "proficiency": row.required_proficiency,
                }
                for row in goal.skills
                if row.role == "start"
            ]
            path = self._paths.latest(goal.id)
            path_data: dict | None = None
            if path is not None:
                learned_map = self._paths.learned_by_step(path.id)
                path_data = {
                    "version": path.version,
                    "weekly_hours": round(path.weekly_minutes / 60, 1),
                    "total_estimated_minutes": path.total_estimated_minutes,
                    "ai_status": path.ai_status,
                    "steps": [
                        {
                            "position": step.position,
                            "title": step.title,
                            "status": step.status,
                            "transfer": step.transfer,
                            "estimated_minutes": step.estimated_minutes,
                            "scheduled_start": step.scheduled_start.isoformat(),
                            "lessons_learned": len(learned_map.get(step.id, set())),
                            "lessons_total": LESSON_COUNT,
                        }
                        for step in sorted(path.steps, key=lambda item: item.position)
                    ],
                }
            goals_data.append(
                {
                    "id": goal.id,
                    "title": goal.title,
                    "kind": goal.kind,
                    "description": goal.description,
                    "starting_skills": starting_skills,
                    "target_skills": target_skills,
                    "learning_path": path_data,
                }
            )

        return {
            "display_name": profile.display_name,
            "weekly_hours": round(profile.weekly_minutes / 60, 1),
            "current_route": current_route,
            "current_skills": current_skills,
            "goals": goals_data,
        }

    def _skill_label(self, skill_id: int | None, custom_name: str | None) -> str:
        if skill_id is not None:
            return self._catalog.require(skill_id).name
        return custom_name or ""

    def _starting_names(self, goal: Goal, profile: Profile) -> list[str]:
        starts = [row for row in goal.skills if row.role == "start"]
        if starts:
            return [
                self._catalog.require(row.skill_id).name
                if row.skill_id is not None
                else (row.custom_name or "")
                for row in starts
            ]
        return [
            self._catalog.require(row.skill_id).name
            if row.skill_id is not None
            else (row.custom_name or "")
            for row in profile.skills
        ]

    def _read(self, path: LearningPath) -> PathRead:
        by_step = _edges_by_step(self._paths.edges(path.id))
        steps = sorted(path.steps, key=lambda step: step.position)
        return PathRead(
            id=path.id,
            goal_id=path.goal_id,
            analysis_id=path.analysis_id,
            version=path.version,
            total_estimated_minutes=path.total_estimated_minutes,
            weekly_minutes=path.weekly_minutes,
            anchor_date=path.anchor_date,
            ai_status=path.ai_status,
            fallback_reason=path.fallback_reason,
            critic_document=path.critic_document,
            steps=[self._step_read(step, by_step.get(step.id, [])) for step in steps],
        )

    def _step_read(self, step: LearningStep, prerequisite_ids: list[int]) -> StepRead:
        return StepRead(
            id=step.id,
            path_id=step.path_id,
            skill_id=step.skill_id,
            custom_name=step.custom_name,
            title=step.title,
            description=step.description,
            objectives=_parse_objectives(step.objectives),
            exercise=step.exercise,
            estimated_minutes=step.estimated_minutes,
            position=step.position,
            transfer=step.transfer,
            reason=rewrite_reason(step.reason),
            status=step.status,
            scheduled_start=step.scheduled_start,
            completed_at=step.completed_at,
            prerequisite_step_ids=prerequisite_ids,
        )


def _parse_objectives(raw: str) -> list[str]:
    if not raw.strip():
        return []
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [str(item) for item in data if str(item).strip()]
    except json.JSONDecodeError:
        pass
    return [line.strip() for line in raw.splitlines() if line.strip()]


def _next(steps: list[LearningStep]) -> LearningStep | None:
    open_steps = [step for step in steps if step.status != COMPLETED]
    if not open_steps:
        return None
    return min(open_steps, key=lambda step: step.position)


def _edges_by_step(edges: list) -> dict[int, list[int]]:
    grouped: dict[int, list[int]] = {}
    for edge in edges:
        grouped.setdefault(edge.step_id, []).append(edge.prerequisite_step_id)
    return grouped


def _reschedule_note(weekly_minutes: int, missed_days: int) -> str:
    hours = weekly_minutes / 60
    amount = str(int(hours)) if hours.is_integer() else f"{hours:.1f}"
    unit = "hour" if hours == 1 else "hours"
    if missed_days == 0:
        return f"Weekly time is now {amount} {unit}. The remaining steps moved."
    days = "day" if missed_days == 1 else "days"
    return (
        f"Weekly time is now {amount} {unit}. {missed_days} missed {days} "
        "moved the remaining steps."
    )


def reschedule_active_paths_for_profile(
    session: Session,
    profile_id: int,
    weekly_minutes: int,
) -> None:
    """Reschedule remaining steps on every active path when weekly hours change."""
    goals = GoalRepository(session).list_for_profile(profile_id)
    paths = PathRepository(session)
    today = datetime.now(UTC).date()
    note = _reschedule_note(weekly_minutes, 0)
    for goal in goals:
        path = paths.latest(goal.id)
        if path is None or not path.steps:
            continue
        remaining = [step for step in path.steps if step.status != COMPLETED]
        if remaining:
            dates = pack([step.estimated_minutes for step in remaining], weekly_minutes, today)
            for step, day in zip(remaining, dates, strict=True):
                step.scheduled_start = day
        path.weekly_minutes = weekly_minutes
        path.anchor_date = today
        target = remaining[0] if remaining else path.steps[-1]
        paths.add_event(
            ProgressEvent(
                step_id=target.id,
                from_status=target.status,
                to_status=target.status,
                note=note,
                created_at=datetime.now(UTC),
            )
        )
    session.flush()


def prune_skill_from_latest_path(
    session: Session,
    goal_id: int,
    *,
    skill_id: int | None = None,
    custom_name: str | None = None,
) -> None:
    """Drop an uncompleted step from a goal's latest learning path when removed from its gap."""
    paths = PathRepository(session)
    path = paths.latest(goal_id)
    if path is None or len(path.steps) <= 1:
        return
    target = None
    for step in path.steps:
        if step.status == COMPLETED:
            continue
        if skill_id is not None and step.skill_id == skill_id:
            target = step
            break
        if (
            skill_id is None
            and custom_name is not None
            and step.skill_id is None
            and (step.custom_name or step.title).strip().casefold()
            == custom_name.strip().casefold()
        ):
            target = step
            break
    if target is None:
        return
    removed_title = target.title
    path.steps.remove(target)
    paths.delete_step(target)
    for index, step in enumerate(sorted(path.steps, key=lambda item: item.position)):
        step.position = index + 1
    remaining = [step for step in path.steps if step.status != COMPLETED]
    if remaining:
        dates = pack(
            [step.estimated_minutes for step in remaining],
            path.weekly_minutes,
            path.anchor_date,
        )
        for step, day in zip(remaining, dates, strict=True):
            step.scheduled_start = day
    path.total_estimated_minutes = sum(step.estimated_minutes for step in path.steps)
    anchor_step = remaining[0] if remaining else path.steps[-1]
    paths.add_event(
        ProgressEvent(
            step_id=anchor_step.id,
            from_status=anchor_step.status,
            to_status=anchor_step.status,
            note=f"Removed {removed_title} from this path.",
            created_at=datetime.now(UTC),
        )
    )
    session.flush()
