from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.api.deps import get_catalog
from app.core.database import get_session
from app.domain.skill_graph import SkillCatalog
from app.models.user import User
from app.schemas.auth import AccountUpdate, AuthResponse, LoginRequest, RegisterRequest, SessionRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]


def get_auth_service(session: SessionDep, catalog: CatalogDep) -> AuthService:
    return AuthService(session, catalog)


def get_current_user(
    service: Annotated[AuthService, Depends(get_auth_service)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    return service.user_from_header(authorization)


ServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserDep = Annotated[User, Depends(get_current_user)]


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(body: RegisterRequest, service: ServiceDep) -> AuthResponse:
    return service.register(body)


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, service: ServiceDep) -> AuthResponse:
    return service.login(body)


@router.get("/me", response_model=SessionRead)
def me(user: UserDep, service: ServiceDep) -> SessionRead:
    return service.current_session(user)


@router.patch("/me", response_model=SessionRead)
def update_me(body: AccountUpdate, user: UserDep, service: ServiceDep) -> SessionRead:
    return service.update_account(user, body)
