from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_catalog
from app.core.database import get_session
from app.domain.skill_graph import SkillCatalog
from app.schemas.profile import (
    ProfileCreate,
    ProfileRead,
    ProfileSkillCreate,
    ProfileSkillRead,
    ProfileSkillUpdate,
    ProfileSummary,
    ProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/api/profiles", tags=["profiles"])

SessionDep = Annotated[Session, Depends(get_session)]
CatalogDep = Annotated[SkillCatalog, Depends(get_catalog)]


def get_profile_service(session: SessionDep, catalog: CatalogDep) -> ProfileService:
    return ProfileService(session, catalog)


ServiceDep = Annotated[ProfileService, Depends(get_profile_service)]


@router.get("", response_model=list[ProfileSummary])
def list_profiles(service: ServiceDep) -> list[ProfileSummary]:
    return service.list_profiles()


@router.post("", response_model=ProfileRead, status_code=201)
def create_profile(body: ProfileCreate, service: ServiceDep) -> ProfileRead:
    return service.create(body)


@router.get("/{profile_id}", response_model=ProfileRead)
def get_profile(profile_id: int, service: ServiceDep) -> ProfileRead:
    return service.get(profile_id)


@router.patch("/{profile_id}", response_model=ProfileRead)
def update_profile(profile_id: int, body: ProfileUpdate, service: ServiceDep) -> ProfileRead:
    return service.update(profile_id, body)


@router.post("/{profile_id}/skills", response_model=ProfileSkillRead, status_code=201)
def add_skill(profile_id: int, body: ProfileSkillCreate, service: ServiceDep) -> ProfileSkillRead:
    return service.add_skill(profile_id, body)


@router.patch("/{profile_id}/skills/{row_id}", response_model=ProfileSkillRead)
def update_skill(
    profile_id: int,
    row_id: int,
    body: ProfileSkillUpdate,
    service: ServiceDep,
) -> ProfileSkillRead:
    return service.update_skill(profile_id, row_id, body)


@router.delete("/{profile_id}/skills/{row_id}", status_code=204)
def remove_skill(profile_id: int, row_id: int, service: ServiceDep) -> Response:
    service.remove_skill(profile_id, row_id)
    return Response(status_code=204)
