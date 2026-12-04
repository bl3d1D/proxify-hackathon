from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.goal import GapAnalysis, Goal


class GoalRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_profile(self, profile_id: int) -> list[Goal]:
        statement = (
            select(Goal)
            .options(selectinload(Goal.skills))
            .where(Goal.profile_id == profile_id)
            .order_by(Goal.id)
        )
        return list(self._session.scalars(statement).unique())

    def get(self, goal_id: int) -> Goal | None:
        statement = select(Goal).options(selectinload(Goal.skills)).where(Goal.id == goal_id)
        return self._session.scalar(statement)

    def add(self, goal: Goal) -> Goal:
        self._session.add(goal)
        self._session.flush()
        return goal

    def latest_analysis(self, goal_id: int) -> GapAnalysis | None:
        statement = (
            select(GapAnalysis)
            .where(GapAnalysis.goal_id == goal_id)
            .order_by(GapAnalysis.id.desc())
            .limit(1)
        )
        return self._session.scalar(statement)

    def get_analysis(self, analysis_id: int) -> GapAnalysis | None:
        statement = (
            select(GapAnalysis)
            .options(selectinload(GapAnalysis.goal).selectinload(Goal.skills))
            .where(GapAnalysis.id == analysis_id)
        )
        return self._session.scalar(statement)

    def add_analysis(self, analysis: GapAnalysis) -> GapAnalysis:
        self._session.add(analysis)
        self._session.flush()
        return analysis
