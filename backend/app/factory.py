"""Build the FastAPI application.

Import this module from tests. Importing ``app.main`` also builds an app, which
would open the development database as soon as the test runner loaded it.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, chat, goals, health, notes, paths, profiles, skills
from app.core.config import get_settings
from app.core.database import init_engine, session_scope
from app.core.exceptions import AppError, CatalogError
from app.core.logging import configure_logging
from app.core.migrate import upgrade_database
from app.domain.presets import ensure_presets
from app.domain.skill_graph import SkillCatalog
from app.services.agent_service import AgentService, LLMClient
from app.services.catalog_seed import seed_skills
from app.services.lesson_seed import seed_lessons

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    try:
        catalog = SkillCatalog.load(settings.skills_path)
        ensure_presets(catalog)
    except CatalogError:
        logger.exception("Skill catalog failed validation")
        raise

    init_engine(settings)
    upgrade_database(settings.database_url)
    with session_scope() as session:
        seed_skills(session, catalog)
        lesson_skills = seed_lessons(session, catalog)
    logger.info(
        "Loaded %s catalog skills from %s and stored ten lessons for %s of them",
        len(catalog.skills),
        settings.skills_path.name,
        lesson_skills,
    )

    app = FastAPI(title="Metamorphosis AI", version="0.1.0")
    app.state.catalog = catalog
    app.state.settings = settings
    app.state.agent = AgentService(LLMClient(settings))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(AppError, _handle_app_error)
    app.include_router(health.router)
    app.include_router(skills.router)
    app.include_router(auth.router)
    app.include_router(profiles.router)
    app.include_router(goals.router)
    app.include_router(paths.router)
    app.include_router(notes.router)
    app.include_router(chat.router)
    return app


def _handle_app_error(_request, exc: Exception) -> JSONResponse:
    error = exc if isinstance(exc, AppError) else AppError()
    return JSONResponse(status_code=error.status_code, content={"detail": error.detail})
