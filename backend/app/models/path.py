"""A scheduled path, its steps, and the events that change them."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class LearningPath(Base):
    """One scheduled version of a goal. A later schedule is a new version."""

    __tablename__ = "learning_paths"
    __table_args__ = (Index("ix_learning_paths_goal_id", "goal_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"))
    analysis_id: Mapped[int] = mapped_column(ForeignKey("gap_analyses.id", ondelete="CASCADE"))
    version: Mapped[int]
    total_estimated_minutes: Mapped[int]
    weekly_minutes: Mapped[int]
    anchor_date: Mapped[date] = mapped_column(Date)
    ai_status: Mapped[str] = mapped_column(String(20), default="not_requested")
    fallback_reason: Mapped[str] = mapped_column(String(300), default="")
    critic_document: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    steps: Mapped[list["LearningStep"]] = relationship(
        back_populates="path",
        cascade="all, delete-orphan",
        order_by="LearningStep.position",
    )


class LearningStep(Base):
    """One skill on a path, with a duration and a start date."""

    __tablename__ = "learning_steps"
    __table_args__ = (
        CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_learning_steps_one_identity",
        ),
        Index("ix_learning_steps_path_id", "path_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    path_id: Mapped[int] = mapped_column(ForeignKey("learning_paths.id", ondelete="CASCADE"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id"), nullable=True)
    custom_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    objectives: Mapped[str] = mapped_column(Text, default="")
    estimated_minutes: Mapped[int]
    priority: Mapped[int]
    exercise: Mapped[str] = mapped_column(Text, default="")
    completion_criteria: Mapped[str] = mapped_column(Text, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    transfer: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(20), default="not_started")
    position: Mapped[int]
    scheduled_start: Mapped[date] = mapped_column(Date)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    path: Mapped[LearningPath] = relationship(back_populates="steps")


class StepPrerequisite(Base):
    """The earlier step that must be finished before this one.

    Both steps belong to the same path. The link is a parent catalog skill,
    never a sibling.
    """

    __tablename__ = "step_prerequisites"

    step_id: Mapped[int] = mapped_column(
        ForeignKey("learning_steps.id", ondelete="CASCADE"),
        primary_key=True,
    )
    prerequisite_step_id: Mapped[int] = mapped_column(
        ForeignKey("learning_steps.id", ondelete="CASCADE"),
        primary_key=True,
    )


class LessonProgress(Base):
    """A lesson the account answered correctly for one step."""

    __tablename__ = "lesson_progress"
    __table_args__ = (
        Index("uq_lesson_progress_step", "step_id", "lesson", unique=True),
        Index("ix_lesson_progress_step_id", "step_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("learning_steps.id", ondelete="CASCADE"))
    lesson: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ProgressEvent(Base):
    """A status change, or a note that the remaining steps were re-dated."""

    __tablename__ = "progress_events"
    __table_args__ = (Index("ix_progress_events_step_id", "step_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("learning_steps.id", ondelete="CASCADE"))
    from_status: Mapped[str] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
