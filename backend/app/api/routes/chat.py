from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_agent, get_catalog
from app.api.routes.auth import get_current_user
from app.core.database import get_session
from app.domain.skill_graph import SkillCatalog
from app.models.user import User
from app.schemas.chat import CareerChatHistoryRead, CareerChatReplyRead, CareerChatSend
from app.services.agent_service import AgentService
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/career-chat", tags=["career-chat"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]
AgentDep = Annotated[AgentService, Depends(get_agent)]
UserDep = Annotated[User, Depends(get_current_user)]


def get_chat_service(session: SessionDep, catalog: CatalogDep, agent: AgentDep) -> ChatService:
    return ChatService(session, catalog, agent)


ServiceDep = Annotated[ChatService, Depends(get_chat_service)]


@router.get("/messages", response_model=CareerChatHistoryRead)
def list_messages(service: ServiceDep, user: UserDep) -> CareerChatHistoryRead:
    return service.history(user.id)


@router.post("/messages", response_model=CareerChatReplyRead, status_code=201)
def send_message(
    body: CareerChatSend,
    service: ServiceDep,
    user: UserDep,
) -> CareerChatReplyRead:
    return service.send(user.id, body)


@router.delete("/messages", status_code=204)
def clear_messages(service: ServiceDep, user: UserDep) -> Response:
    service.clear(user.id)
    return Response(status_code=204)
