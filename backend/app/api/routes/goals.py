from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_catalog
from app.api.routes.auth import get_current_user
from app.core.database import get_session
from app.domain.skill_graph import SkillCatalog
from app.models.user import User
from app.schemas.goal import (
    GapAnalysisRead,
    GapSkillAdd,
    GoalCreate,
    GoalRead,
    GoalSkillReplace,
    GoalUpdate,
)
from app.services.gap_service import GapService

router = APIRouter(prefix="/api", tags=["goals"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]
UserDep = Annotated[User, Depends(get_current_user)]


def get_gap_service(session: SessionDep, catalog: CatalogDep) -> GapService:
    return GapService(session, catalog)


ServiceDep = Annotated[GapService, Depends(get_gap_service)]


@router.get("/profiles/{profile_id}/goals", response_model=list[GoalRead])
def list_goals(profile_id: int, service: ServiceDep, user: UserDep) -> list[GoalRead]:
    return service.list_goals(profile_id, user.id)


@router.post("/profiles/{profile_id}/goals", response_model=GoalRead, status_code=201)
def create_goal(
    profile_id: int,
    body: GoalCreate,
    service: ServiceDep,
    user: UserDep,
) -> GoalRead:
    return service.create_goal(profile_id, user.id, body)


@router.get("/goals/{goal_id}", response_model=GoalRead)
def get_goal(goal_id: int, service: ServiceDep, user: UserDep) -> GoalRead:
    return service.get_goal(goal_id, user.id)


@router.patch("/goals/{goal_id}", response_model=GoalRead)
def update_goal(
    goal_id: int,
    body: GoalUpdate,
    service: ServiceDep,
    user: UserDep,
) -> GoalRead:
    return service.update_goal(goal_id, user.id, body)


@router.put("/goals/{goal_id}/skills", response_model=GoalRead)
def replace_goal_skills(
    goal_id: int,
    body: GoalSkillReplace,
    service: ServiceDep,
    user: UserDep,
) -> GoalRead:
    return service.replace_skills(goal_id, user.id, body)


@router.post("/goals/{goal_id}/gap-analysis", response_model=GapAnalysisRead, status_code=201)
def create_gap_analysis(goal_id: int, service: ServiceDep, user: UserDep) -> GapAnalysisRead:
    return service.analyze(goal_id, user.id)


@router.get("/goals/{goal_id}/gap-analysis", response_model=GapAnalysisRead)
def latest_gap_analysis(goal_id: int, service: ServiceDep, user: UserDep) -> GapAnalysisRead:
    return service.latest(goal_id, user.id)


@router.post(
    "/gap-analyses/{analysis_id}/skills",
    response_model=GapAnalysisRead,
    status_code=201,
)
def add_gap_skill(
    analysis_id: int,
    body: GapSkillAdd,
    service: ServiceDep,
    user: UserDep,
) -> GapAnalysisRead:
    return service.add_gap_skill(analysis_id, user.id, body)


@router.delete("/gap-analyses/{analysis_id}/skills/{skill_id}", response_model=GapAnalysisRead)
def remove_gap_skill(
    analysis_id: int,
    skill_id: int,
    service: ServiceDep,
    user: UserDep,
) -> GapAnalysisRead:
    return service.remove_gap_skill(analysis_id, user.id, skill_id)
