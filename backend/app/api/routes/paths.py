from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_agent, get_catalog
from app.api.routes.auth import get_current_user
from app.core.database import get_session
from app.domain.skill_graph import SkillCatalog
from app.models.user import User
from app.schemas.path import (
    AgentStatusRead,
    CareerChatRequest,
    CareerChatResponse,
    CoachRequest,
    CoachResponse,
    LessonAnswers,
    LessonResult,
    LessonsRead,
    PathRead,
    PathStepAdd,
    ProgressRead,
    Reschedule,
    StepRead,
)
from app.services.agent_service import AgentService
from app.services.path_service import PathService

router = APIRouter(prefix="/api", tags=["paths"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]
AgentDep = Annotated[AgentService, Depends(get_agent)]
UserDep = Annotated[User, Depends(get_current_user)]


def get_path_service(session: SessionDep, catalog: CatalogDep, agent: AgentDep) -> PathService:
    return PathService(session, catalog, agent)


ServiceDep = Annotated[PathService, Depends(get_path_service)]


@router.get("/agent/status", response_model=AgentStatusRead)
def agent_status(agent: AgentDep) -> AgentStatusRead:
    return AgentStatusRead.model_validate(agent.status())


@router.post("/agent/chat", response_model=CareerChatResponse)
def agent_chat(
    body: CareerChatRequest,
    service: ServiceDep,
    user: UserDep,
) -> CareerChatResponse:
    return service.career_chat(user.id, body)


@router.post("/goals/{goal_id}/learning-paths", response_model=PathRead, status_code=201)
def create_learning_path(
    goal_id: int,
    service: ServiceDep,
    user: UserDep,
    simulate_failure: bool = Query(default=False),
) -> PathRead:
    return service.create(goal_id, user.id, simulate_failure=simulate_failure)


@router.get("/goals/{goal_id}/learning-path", response_model=PathRead)
def latest_learning_path(goal_id: int, service: ServiceDep, user: UserDep) -> PathRead:
    return service.latest(goal_id, user.id)


@router.get("/learning-paths/{path_id}", response_model=PathRead)
def get_learning_path(path_id: int, service: ServiceDep, user: UserDep) -> PathRead:
    return service.get(path_id, user.id)


@router.post("/learning-steps/{step_id}/start", response_model=StepRead)
def start_step(step_id: int, service: ServiceDep, user: UserDep) -> StepRead:
    return service.start(step_id, user.id)


@router.get("/learning-steps/{step_id}/lessons", response_model=LessonsRead)
def list_lessons(step_id: int, service: ServiceDep, user: UserDep) -> LessonsRead:
    return service.lessons(step_id, user.id)


@router.post("/learning-steps/{step_id}/lessons/{lesson_number}", response_model=LessonResult)
def answer_lesson(
    step_id: int,
    lesson_number: int,
    body: LessonAnswers,
    service: ServiceDep,
    user: UserDep,
) -> LessonResult:
    return service.answer(step_id, lesson_number, user.id, body)


@router.post("/learning-steps/{step_id}/coach", response_model=CoachResponse)
def coach_step(
    step_id: int,
    body: CoachRequest,
    service: ServiceDep,
    user: UserDep,
) -> CoachResponse:
    return service.coach(step_id, user.id, body)


@router.post("/learning-steps/{step_id}/complete", response_model=StepRead)
def complete_step(step_id: int, service: ServiceDep, user: UserDep) -> StepRead:
    return service.complete(step_id, user.id)


@router.get("/learning-paths/{path_id}/next", response_model=StepRead)
def next_step(path_id: int, service: ServiceDep, user: UserDep) -> StepRead:
    return service.next_step(path_id, user.id)


@router.get("/learning-paths/{path_id}/progress", response_model=ProgressRead)
def path_progress(path_id: int, service: ServiceDep, user: UserDep) -> ProgressRead:
    return service.progress(path_id, user.id)


@router.post("/learning-paths/{path_id}/reschedule", response_model=PathRead)
def reschedule_path(
    path_id: int,
    body: Reschedule,
    service: ServiceDep,
    user: UserDep,
) -> PathRead:
    return service.reschedule(path_id, user.id, body)


@router.post("/learning-paths/{path_id}/steps", response_model=PathRead, status_code=201)
def add_path_step(
    path_id: int,
    body: PathStepAdd,
    service: ServiceDep,
    user: UserDep,
) -> PathRead:
    return service.add_step(path_id, user.id, body)


@router.delete("/learning-paths/{path_id}/steps/{step_id}", response_model=PathRead)
def remove_path_step(
    path_id: int,
    step_id: int,
    service: ServiceDep,
    user: UserDep,
) -> PathRead:
    return service.remove_step(path_id, step_id, user.id)
