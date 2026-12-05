from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Goal(Base):
    """What this account is aiming at: a role, a project, or a new stack."""

    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    skills: Mapped[list["GoalSkill"]] = relationship(
        back_populates="goal",
        cascade="all, delete-orphan",
        order_by="GoalSkill.id",
    )
    analyses: Mapped[list["GapAnalysis"]] = relationship(
        back_populates="goal",
        cascade="all, delete-orphan",
        order_by="GapAnalysis.id",
    )

    __table_args__ = (Index("ix_goals_profile_id", "profile_id"),)


class GoalSkill(Base):
    """A skill the goal asks for.

    Either ``skill_id`` points at the catalog, or ``custom_name`` is a name
    the catalog does not list. ``role`` is ``target`` for a skill the goal asks
    for, or ``start`` for a skill the person already had when they saved it.
    On a start row, ``required_proficiency`` stores the level they had.
    """

    __tablename__ = "goal_skills"
    __table_args__ = (
        CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_goal_skills_one_identity",
        ),
        Index(
            "uq_goal_skill_catalog",
            "goal_id",
            "role",
            "skill_id",
            unique=True,
            sqlite_where=text("skill_id IS NOT NULL"),
        ),
        Index(
            "uq_goal_skill_custom",
            "goal_id",
            "role",
            "custom_name",
            unique=True,
            sqlite_where=text("custom_name IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id"), nullable=True)
    custom_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    required_proficiency: Mapped[str] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(20), default="target", server_default="target")

    goal: Mapped[Goal] = relationship(back_populates="skills")


class GapAnalysis(Base):
    """One deterministic classification, plus later add and remove edits."""

    __tablename__ = "gap_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(20))
    document: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    goal: Mapped[Goal] = relationship(back_populates="analyses")

    __table_args__ = (Index("ix_gap_analyses_goal_id", "goal_id"),)
