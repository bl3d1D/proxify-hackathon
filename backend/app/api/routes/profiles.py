from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_catalog
from app.api.routes.auth import get_current_user
from app.core.database import get_session
from app.core.exceptions import ProfileNotFound
from app.domain.skill_graph import SkillCatalog
from app.models.user import User
from app.schemas.profile import (
    ProfileRead,
    ProfileSkillCreate,
    ProfileSkillRead,
    ProfileSkillUpdate,
    ProfileStrengthRead,
    ProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/api/profiles", tags=["profiles"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]
UserDep = Annotated[User, Depends(get_current_user)]


def get_profile_service(session: SessionDep, catalog: CatalogDep) -> ProfileService:
    return ProfileService(session, catalog)


ServiceDep = Annotated[ProfileService, Depends(get_profile_service)]


@router.get("", status_code=404)
def list_profiles() -> None:
    """There is no directory of profiles. A caller cannot browse other people."""

    raise ProfileNotFound()


@router.get("/{profile_id}", response_model=ProfileRead)
def get_profile(profile_id: int, service: ServiceDep, user: UserDep) -> ProfileRead:
    return service.get(profile_id, user.id)


@router.patch("/{profile_id}", response_model=ProfileRead)
def update_profile(
    profile_id: int,
    body: ProfileUpdate,
    service: ServiceDep,
    user: UserDep,
) -> ProfileRead:
    return service.update(profile_id, user.id, body)


@router.post("/{profile_id}/skills", response_model=ProfileSkillRead, status_code=201)
def add_skill(
    profile_id: int,
    body: ProfileSkillCreate,
    service: ServiceDep,
    user: UserDep,
) -> ProfileSkillRead:
    return service.add_skill(profile_id, user.id, body)


@router.patch("/{profile_id}/skills/{row_id}", response_model=ProfileSkillRead)
def update_skill(
    profile_id: int,
    row_id: int,
    body: ProfileSkillUpdate,
    service: ServiceDep,
    user: UserDep,
) -> ProfileSkillRead:
    return service.update_skill(profile_id, user.id, row_id, body)


@router.delete("/{profile_id}/skills/{row_id}", status_code=204)
def remove_skill(profile_id: int, row_id: int, service: ServiceDep, user: UserDep) -> Response:
    service.remove_skill(profile_id, user.id, row_id)
    return Response(status_code=204)


@router.get("/{profile_id}/strength", response_model=ProfileStrengthRead)
def profile_strength(
    profile_id: int,
    service: ServiceDep,
    user: UserDep,
) -> ProfileStrengthRead:
    return service.strength(profile_id, user.id)
