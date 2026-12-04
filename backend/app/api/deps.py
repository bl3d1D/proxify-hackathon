from fastapi import Request

from app.domain.skill_graph import SkillCatalog


def get_catalog(request: Request) -> SkillCatalog:
    return request.app.state.catalog
