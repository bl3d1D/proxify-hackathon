from fastapi import Request

from app.domain.skill_graph import SkillCatalog
from app.services.agent_service import AgentService


def get_catalog(request: Request) -> SkillCatalog:
    return request.app.state.catalog


def get_agent(request: Request) -> AgentService:
    return request.app.state.agent
