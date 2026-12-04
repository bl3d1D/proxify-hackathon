from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.profile import Profile, ProfileSkill


class ProfileRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, profile: Profile) -> Profile:
        self._session.add(profile)
        self._session.flush()
        return profile

    def get(self, profile_id: int) -> Profile | None:
        statement = (
            select(Profile).options(selectinload(Profile.skills)).where(Profile.id == profile_id)
        )
        return self._session.scalar(statement)

    def get_for_user(self, user_id: int) -> Profile | None:
        statement = (
            select(Profile).options(selectinload(Profile.skills)).where(Profile.user_id == user_id)
        )
        return self._session.scalar(statement)

    def get_skill(self, profile_id: int, row_id: int) -> ProfileSkill | None:
        statement = select(ProfileSkill).where(
            ProfileSkill.id == row_id,
            ProfileSkill.profile_id == profile_id,
        )
        return self._session.scalar(statement)

    def find_catalog_skill(self, profile_id: int, skill_id: int) -> ProfileSkill | None:
        statement = select(ProfileSkill).where(
            ProfileSkill.profile_id == profile_id,
            ProfileSkill.skill_id == skill_id,
        )
        return self._session.scalar(statement)

    def find_custom_skill(self, profile_id: int, custom_name: str) -> ProfileSkill | None:
        statement = select(ProfileSkill).where(
            ProfileSkill.profile_id == profile_id,
            ProfileSkill.custom_name == custom_name,
        )
        return self._session.scalar(statement)

    def delete_skill(self, row: ProfileSkill) -> None:
        self._session.delete(row)
        self._session.flush()
