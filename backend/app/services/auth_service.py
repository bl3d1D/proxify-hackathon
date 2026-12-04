"""Account registration and login.

Register creates the account and its profile together. Login checks the
password hash and returns a signed token. A missing account and a wrong
password produce the same error.
"""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    CurrentPasswordRequired,
    CurrentPasswordWrong,
    EmailTaken,
    InvalidCredentials,
    NotAuthenticated,
    ProfileNotFound,
)
from app.core.passwords import hash_password, verify_password
from app.core.tokens import issue_access_token, read_user_id
from app.domain.skill_graph import SkillCatalog
from app.models.profile import Profile
from app.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AccountUpdate,
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    SessionRead,
    UserRead,
)
from app.schemas.profile import ProfileRead
from app.services.profile_service import ProfileService

_UNKNOWN_PASSWORD_HASH = hash_password("unknown-account")


class AuthService:
    def __init__(self, session: Session, catalog: SkillCatalog) -> None:
        self._session = session
        self._users = UserRepository(session)
        self._profiles = ProfileRepository(session)
        self._profile_service = ProfileService(session, catalog)

    def register(self, data: RegisterRequest) -> AuthResponse:
        if self._users.by_email(data.email) is not None:
            raise EmailTaken()
        now = datetime.now(UTC)
        user = self._users.add(
            User(
                email=data.email,
                password_hash=hash_password(data.password),
                created_at=now,
            )
        )
        profile = self._profiles.add(
            Profile(
                user_id=user.id,
                display_name=data.display_name,
                weekly_minutes=data.weekly_minutes,
                created_at=now,
                updated_at=now,
            )
        )
        return self._response(user, profile)

    def login(self, data: LoginRequest) -> AuthResponse:
        user = self._users.by_email(data.email)
        stored = user.password_hash if user is not None else _UNKNOWN_PASSWORD_HASH
        if user is None or not verify_password(data.password, stored):
            raise InvalidCredentials()
        profile = self._profiles.get_for_user(user.id)
        if profile is None:
            raise ProfileNotFound()
        return self._response(user, profile)

    def current_session(self, user: User) -> SessionRead:
        profile = self._profiles.get_for_user(user.id)
        if profile is None:
            raise ProfileNotFound()
        return SessionRead(
            user=UserRead(id=user.id, email=user.email),
            profile=self._present(profile),
        )

    def update_account(self, user: User, data: AccountUpdate) -> SessionRead:
        email_changed = data.email is not None and data.email != user.email
        password_changed = data.new_password is not None
        if email_changed or password_changed:
            if not data.current_password:
                raise CurrentPasswordRequired()
            if not verify_password(data.current_password, user.password_hash):
                raise CurrentPasswordWrong()
        if email_changed and data.email is not None:
            if self._users.by_email(data.email) is not None:
                raise EmailTaken()
            user.email = data.email
        if password_changed and data.new_password is not None:
            user.password_hash = hash_password(data.new_password)
        profile = self._profiles.get_for_user(user.id)
        if profile is None:
            raise ProfileNotFound()
        if data.display_name is not None:
            profile.display_name = data.display_name
            profile.updated_at = datetime.now(UTC)
        self._session.flush()
        return SessionRead(
            user=UserRead(id=user.id, email=user.email),
            profile=self._present(profile),
        )

    def user_from_header(self, authorization: str | None) -> User:
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise NotAuthenticated()
        settings = get_settings()
        user_id = read_user_id(token.strip(), settings.jwt_secret)
        user = self._users.get(user_id)
        if user is None:
            raise NotAuthenticated()
        return user

    def _response(self, user: User, profile: Profile) -> AuthResponse:
        settings = get_settings()
        return AuthResponse(
            access_token=issue_access_token(user.id, settings.jwt_secret, settings.jwt_ttl_hours),
            user=UserRead(id=user.id, email=user.email),
            profile=self._present(profile),
        )

    def _present(self, profile: Profile) -> ProfileRead:
        return self._profile_service.present(profile)
