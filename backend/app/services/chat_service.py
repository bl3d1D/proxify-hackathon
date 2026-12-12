"""Career path chat service grounded in the developer's profile, goals, and upskill checks."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ProfileNotFound
from app.domain.gap import (
    LEVEL_DISPLAY,
    GoalTarget,
    HeldSkill,
    check_upskill_opportunities,
)
from app.domain.skill_graph import SkillCatalog
from app.models.chat import CareerMessage
from app.models.profile import Profile
from app.repositories.chat_repository import ChatRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.chat import (
    CareerChatHistoryRead,
    CareerChatReplyRead,
    CareerChatSend,
    CareerMessageRead,
)
from app.schemas.path import AgentStatusRead
from app.services.agent_service import AgentService


class ChatService:
    def __init__(
        self,
        session: Session,
        catalog: SkillCatalog,
        agent: AgentService,
    ) -> None:
        self._session = session
        self._catalog = catalog
        self._agent = agent
        self._profiles = ProfileRepository(session)
        self._goals = GoalRepository(session)
        self._chat = ChatRepository(session)

    def history(self, user_id: int) -> CareerChatHistoryRead:
        profile = self._profile(user_id)
        rows = self._chat.list_for_profile(profile.id)
        return CareerChatHistoryRead(
            agent=AgentStatusRead.model_validate(self._agent.status()),
            messages=[_present(row) for row in rows],
        )

    def send(self, user_id: int, body: CareerChatSend) -> CareerChatReplyRead:
        profile = self._profile(user_id)
        prior = self._chat.list_for_profile(profile.id)
        now = datetime.now(UTC)
        user_row = CareerMessage(
            profile_id=profile.id,
            role="user",
            content=body.message,
            source="user",
            model="",
            fallback_reason="",
            created_at=now,
        )
        self._chat.add(user_row)

        current_skills, upskill_lines, goals_summary = self._career_context(profile)
        reply = self._agent.career_chat(
            display_name=profile.display_name,
            weekly_minutes=profile.weekly_minutes,
            current_skills=current_skills,
            upskill_opportunities=upskill_lines,
            goals_summary=goals_summary,
            history=[{"role": row.role, "content": row.content} for row in prior[-10:]],
            message=body.message,
            simulate_failure=body.simulate_failure,
        )
        assistant_row = CareerMessage(
            profile_id=profile.id,
            role="assistant",
            content=reply.answer,
            source=reply.source,
            model=reply.model,
            fallback_reason=reply.fallback_reason,
            created_at=datetime.now(UTC),
        )
        self._chat.add(assistant_row)
        return CareerChatReplyRead(
            user_message=_present(user_row),
            assistant_message=_present(assistant_row),
        )

    def clear(self, user_id: int) -> None:
        profile = self._profile(user_id)
        self._chat.clear_for_profile(profile.id)

    def _profile(self, user_id: int) -> Profile:
        profile = self._profiles.get_for_user(user_id)
        if profile is None:
            raise ProfileNotFound()
        return profile

    def _career_context(self, profile: Profile) -> tuple[list[str], list[str], list[str]]:
        goals = self._goals.list_for_profile(profile.id)
        held: list[HeldSkill] = [
            HeldSkill(
                skill_id=row.skill_id,
                custom_name=row.custom_name,
                proficiency=row.proficiency,
            )
            for row in profile.skills
        ]
        targets: list[GoalTarget] = []
        goals_summary: list[str] = []
        for goal in goals:
            target_names: list[str] = []
            for row in goal.skills:
                name = (
                    self._catalog.require(row.skill_id).name
                    if row.skill_id is not None
                    else (row.custom_name or "")
                )
                if row.role == "start":
                    held.append(
                        HeldSkill(
                            skill_id=row.skill_id,
                            custom_name=row.custom_name,
                            proficiency=row.required_proficiency,
                        )
                    )
                else:
                    targets.append(
                        GoalTarget(
                            skill_id=row.skill_id,
                            custom_name=row.custom_name,
                            required_proficiency=row.required_proficiency,
                        )
                    )
                    target_names.append(f"{name} ({row.required_proficiency})")
            if target_names:
                goals_summary.append(f"{goal.title}: {', '.join(target_names)}")
            else:
                goals_summary.append(goal.title)

        seen: dict[str, str] = {}
        for item in held:
            name = (
                self._catalog.require(item.skill_id).name
                if item.skill_id is not None
                else (item.custom_name or "")
            )
            if name:
                seen[name] = LEVEL_DISPLAY.get(item.proficiency, item.proficiency)
        current_skills = [f"{name} ({level})" for name, level in seen.items()]

        opportunities = check_upskill_opportunities(self._catalog, tuple(held), tuple(targets))
        upskill_lines = [
            f"{item.name}: {LEVEL_DISPLAY[item.current_proficiency]} -> {item.target_proficiency}"
            for item in opportunities[:5]
        ]
        return current_skills, upskill_lines, goals_summary


def _present(row: CareerMessage) -> CareerMessageRead:
    return CareerMessageRead(
        id=row.id,
        role=row.role,
        content=row.content,
        source=row.source,
        model=row.model,
        fallback_reason=row.fallback_reason,
        created_at=row.created_at,
    )
