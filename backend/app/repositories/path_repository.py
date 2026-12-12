from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.path import (
    LearningPath,
    LearningStep,
    LessonProgress,
    ProgressEvent,
    StepPrerequisite,
)


class PathRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, path: LearningPath) -> LearningPath:
        self._session.add(path)
        self._session.flush()
        return path

    def next_version(self, goal_id: int) -> int:
        statement = select(func.max(LearningPath.version)).where(LearningPath.goal_id == goal_id)
        current = self._session.scalar(statement)
        return (current or 0) + 1

    def latest(self, goal_id: int) -> LearningPath | None:
        statement = (
            select(LearningPath)
            .options(selectinload(LearningPath.steps))
            .where(LearningPath.goal_id == goal_id)
            .order_by(LearningPath.version.desc(), LearningPath.id.desc())
            .limit(1)
        )
        return self._session.scalar(statement)

    def get(self, path_id: int) -> LearningPath | None:
        statement = (
            select(LearningPath)
            .options(selectinload(LearningPath.steps))
            .where(LearningPath.id == path_id)
        )
        return self._session.scalar(statement)

    def get_step(self, step_id: int) -> LearningStep | None:
        statement = (
            select(LearningStep)
            .options(selectinload(LearningStep.path).selectinload(LearningPath.steps))
            .where(LearningStep.id == step_id)
        )
        return self._session.scalar(statement)

    def edges(self, path_id: int) -> list[StepPrerequisite]:
        statement = (
            select(StepPrerequisite)
            .join(LearningStep, LearningStep.id == StepPrerequisite.step_id)
            .where(LearningStep.path_id == path_id)
        )
        return list(self._session.scalars(statement))

    def add_edge(self, step_id: int, prerequisite_step_id: int) -> None:
        self._session.add(
            StepPrerequisite(step_id=step_id, prerequisite_step_id=prerequisite_step_id)
        )
        self._session.flush()

    def delete_step_edges(self, step_id: int) -> None:
        statement = delete(StepPrerequisite).where(
            or_(
                StepPrerequisite.step_id == step_id,
                StepPrerequisite.prerequisite_step_id == step_id,
            )
        )
        self._session.execute(statement)
        self._session.flush()

    def delete_step(self, step: LearningStep) -> None:
        self.delete_step_edges(step.id)
        self._session.delete(step)
        self._session.flush()

    def add_event(self, event: ProgressEvent) -> ProgressEvent:
        self._session.add(event)
        self._session.flush()
        return event

    def learned_lessons(self, step_id: int) -> set[int]:
        statement = select(LessonProgress.lesson).where(LessonProgress.step_id == step_id)
        return set(self._session.scalars(statement))

    def learned_by_step(self, path_id: int) -> dict[int, set[int]]:
        statement = (
            select(LessonProgress.step_id, LessonProgress.lesson)
            .join(LearningStep, LearningStep.id == LessonProgress.step_id)
            .where(LearningStep.path_id == path_id)
        )
        grouped: dict[int, set[int]] = {}
        for step_id, lesson in self._session.execute(statement):
            grouped.setdefault(step_id, set()).add(lesson)
        return grouped

    def add_lesson(self, row: LessonProgress) -> None:
        self._session.add(row)
        self._session.flush()

    def events(self, path_id: int) -> list[ProgressEvent]:
        statement = (
            select(ProgressEvent)
            .join(LearningStep, LearningStep.id == ProgressEvent.step_id)
            .where(LearningStep.path_id == path_id)
            .order_by(ProgressEvent.id.desc())
            .limit(20)
        )
        return list(self._session.scalars(statement))
