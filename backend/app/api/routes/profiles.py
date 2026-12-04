from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.orm import Session

from app.api.deps import get_catalog
from app.core.database import get_session
from app.core.exceptions import ProfileNotFound
from app.domain.skill_graph import SkillCatalog
from app.schemas.profile import (
    ProfileCreate,
    ProfileCreated,
    ProfileRead,
    ProfileSkillCreate,
    ProfileSkillRead,
    ProfileSkillUpdate,
    ProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/api/profiles", tags=["profiles"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]


def get_profile_service(session: SessionDep, catalog: CatalogDep) -> ProfileService:
    return ProfileService(session, catalog)


def get_access_token(authorization: Annotated[str | None, Header()] = None) -> str:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise ProfileNotFound()
    return token.strip()


ServiceDep = Annotated[ProfileService, Depends(get_profile_service)]
TokenDep = Annotated[str, Depends(get_access_token)]


@router.get("", status_code=404)
def list_profiles() -> None:
    """There is no directory of profiles. A caller cannot browse other people."""

    raise ProfileNotFound()


@router.post("", response_model=ProfileCreated, status_code=201)
def create_profile(body: ProfileCreate, service: ServiceDep) -> ProfileCreated:
    return service.create(body)


@router.get("/{profile_id}", response_model=ProfileRead)
def get_profile(profile_id: int, service: ServiceDep, token: TokenDep) -> ProfileRead:
    return service.get(profile_id, token)


@router.patch("/{profile_id}", response_model=ProfileRead)
def update_profile(
    profile_id: int,
    body: ProfileUpdate,
    service: ServiceDep,
    token: TokenDep,
) -> ProfileRead:
    return service.update(profile_id, token, body)


@router.post("/{profile_id}/skills", response_model=ProfileSkillRead, status_code=201)
def add_skill(
    profile_id: int,
    body: ProfileSkillCreate,
    service: ServiceDep,
    token: TokenDep,
) -> ProfileSkillRead:
    return service.add_skill(profile_id, token, body)


@router.patch("/{profile_id}/skills/{row_id}", response_model=ProfileSkillRead)
def update_skill(
    profile_id: int,
    row_id: int,
    body: ProfileSkillUpdate,
    service: ServiceDep,
    token: TokenDep,
) -> ProfileSkillRead:
    return service.update_skill(profile_id, token, row_id, body)


@router.delete("/{profile_id}/skills/{row_id}", status_code=204)
def remove_skill(profile_id: int, row_id: int, service: ServiceDep, token: TokenDep) -> Response:
    service.remove_skill(profile_id, token, row_id)
    return Response(status_code=204)
