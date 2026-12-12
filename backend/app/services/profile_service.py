"""Profile use cases.

A profile is the person. Skills on it are skills they already have. This
service checks the catalog and the one-identity rule. It does not compare
those skills with a goal. That is gap analysis, and it is a later slice.
"""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import (
    DuplicateProfileSkill,
    ProfileNotFound,
    ProfileSkillNotFound,
    UnknownCatalogSkill,
)
from app.domain.role_skills import compute_profile_strength
from app.domain.skill_graph import SkillCatalog
from app.models.profile import Profile, ProfileSkill
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import (
    Proficiency,
    ProfileRead,
    ProfileSkillCreate,
    ProfileSkillRead,
    ProfileSkillUpdate,
    ProfileStrengthRead,
    ProfileUpdate,
    RadarAxisRead,
)
from app.services.path_service import reschedule_active_paths_for_profile


class ProfileService:
    def __init__(self, session: Session, catalog: SkillCatalog) -> None:
        self._session = session
        self._catalog = catalog
        self._profiles = ProfileRepository(session)

    def get(self, profile_id: int, user_id: int) -> ProfileRead:
        return self._read(self._require(profile_id, user_id))

    def update(self, profile_id: int, user_id: int, data: ProfileUpdate) -> ProfileRead:
        profile = self._require(profile_id, user_id)
        hours_changed = profile.weekly_minutes != data.weekly_minutes
        profile.display_name = data.display_name
        profile.weekly_minutes = data.weekly_minutes
        profile.updated_at = datetime.now(UTC)
        self._session.flush()
        if hours_changed:
            reschedule_active_paths_for_profile(self._session, profile.id, data.weekly_minutes)
        return self._read(profile)

    def add_skill(
        self,
        profile_id: int,
        user_id: int,
        data: ProfileSkillCreate,
    ) -> ProfileSkillRead:
        profile = self._require(profile_id, user_id)
        self._ensure_new(profile_id, data)
        now = datetime.now(UTC)
        row = ProfileSkill(
            profile_id=profile.id,
            skill_id=data.skill_id,
            custom_name=data.custom_name,
            proficiency=data.proficiency.value,
            years_experience=data.years_experience,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        profile.updated_at = now
        self._session.flush()
        return self._skill_read(row)

    def update_skill(
        self,
        profile_id: int,
        user_id: int,
        row_id: int,
        data: ProfileSkillUpdate,
    ) -> ProfileSkillRead:
        profile = self._require(profile_id, user_id)
        row = self._profiles.get_skill(profile_id, row_id)
        if row is None:
            raise ProfileSkillNotFound()
        now = datetime.now(UTC)
        row.proficiency = data.proficiency.value
        row.years_experience = data.years_experience
        row.updated_at = now
        profile.updated_at = now
        self._session.flush()
        return self._skill_read(row)

    def remove_skill(self, profile_id: int, user_id: int, row_id: int) -> None:
        profile = self._require(profile_id, user_id)
        row = self._profiles.get_skill(profile_id, row_id)
        if row is None:
            raise ProfileSkillNotFound()
        self._profiles.delete_skill(row)
        profile.updated_at = datetime.now(UTC)
        self._session.flush()

    def strength(self, profile_id: int, user_id: int) -> ProfileStrengthRead:
        profile = self._require(profile_id, user_id)
        pairs: list[tuple[str, str]] = []
        for row in profile.skills:
            name = (
                self._catalog.require(row.skill_id).name
                if row.skill_id is not None
                else (row.custom_name or "")
            )
            if name:
                pairs.append((name, row.proficiency))
        axes = compute_profile_strength(pairs)
        return ProfileStrengthRead(
            profile_id=profile.id,
            axes=[
                RadarAxisRead(
                    domain=axis.domain,
                    score=axis.score,
                    matched_skills=axis.matched_skills,
                )
                for axis in axes
            ],
        )

    def _require(self, profile_id: int, user_id: int) -> Profile:
        profile = self._profiles.get(profile_id)
        if profile is None or profile.user_id != user_id:
            raise ProfileNotFound()
        return profile

    def _ensure_new(self, profile_id: int, data: ProfileSkillCreate) -> None:
        if data.skill_id is not None:
            if data.skill_id not in self._catalog.by_id:
                raise UnknownCatalogSkill(data.skill_id)
            if self._profiles.find_catalog_skill(profile_id, data.skill_id) is not None:
                raise DuplicateProfileSkill()
            return
        if data.custom_name is None:
            return
        if self._profiles.find_custom_skill(profile_id, data.custom_name) is not None:
            raise DuplicateProfileSkill()

    def present(self, profile: Profile) -> ProfileRead:
        return self._read(profile)

    def _read(self, profile: Profile) -> ProfileRead:
        return ProfileRead(
            id=profile.id,
            display_name=profile.display_name,
            weekly_minutes=profile.weekly_minutes,
            skills=[self._skill_read(row) for row in profile.skills],
        )

    def _skill_read(self, row: ProfileSkill) -> ProfileSkillRead:
        skill_name = None
        if row.skill_id is not None:
            skill_name = self._catalog.require(row.skill_id).name
        return ProfileSkillRead(
            id=row.id,
            skill_id=row.skill_id,
            skill_name=skill_name,
            custom_name=row.custom_name,
            proficiency=Proficiency(row.proficiency),
            years_experience=row.years_experience,
        )
