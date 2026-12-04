from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.skill import Skill


class Profile(Base):
    """The developer record for one account. Another account cannot open it."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
    )
    display_name: Mapped[str] = mapped_column(String(120))
    weekly_minutes: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    skills: Mapped[list["ProfileSkill"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileSkill.id",
    )


class ProfileSkill(Base):
    """A skill the developer already has.

    Either ``skill_id`` points at the catalog, or ``custom_name`` holds a skill
    the catalog does not list. Never both, and never neither.
    """

    __tablename__ = "profile_skills"
    __table_args__ = (
        CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_profile_skills_one_identity",
        ),
        Index("ix_profile_skills_profile_id", "profile_id"),
        Index(
            "uq_profile_skill_catalog",
            "profile_id",
            "skill_id",
            unique=True,
            sqlite_where=text("skill_id IS NOT NULL"),
        ),
        Index(
            "uq_profile_skill_custom",
            "profile_id",
            "custom_name",
            unique=True,
            sqlite_where=text("custom_name IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id"), nullable=True)
    custom_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    proficiency: Mapped[str] = mapped_column(String(20))
    years_experience: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    profile: Mapped[Profile] = relationship(back_populates="skills")
    skill: Mapped[Skill | None] = relationship()
