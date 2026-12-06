"""The ten lessons stored for a skill, and the questions that close each one."""

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class SkillLesson(Base):
    """One of the ten lessons for a catalog skill or a custom name.

    The text is written by the Python lesson builder and then read from here.
    A path does not build the lesson again.
    """

    __tablename__ = "skill_lessons"
    __table_args__ = (
        CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_skill_lessons_one_identity",
        ),
        Index(
            "uq_skill_lesson_catalog",
            "skill_id",
            "number",
            unique=True,
            sqlite_where=text("skill_id IS NOT NULL"),
        ),
        Index(
            "uq_skill_lesson_custom",
            "custom_name",
            "number",
            unique=True,
            sqlite_where=text("custom_name IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    custom_name: Mapped[str | None] = mapped_column(String(200))
    number: Mapped[int]
    title: Mapped[str] = mapped_column(String(500))
    paragraphs: Mapped[str] = mapped_column(Text)

    questions: Mapped[list["SkillLessonQuestion"]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="SkillLessonQuestion.position",
    )


class SkillLessonQuestion(Base):
    """One question on a stored lesson. The answer index stays on the server."""

    __tablename__ = "skill_lesson_questions"
    __table_args__ = (Index("uq_skill_lesson_question", "lesson_id", "position", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("skill_lessons.id", ondelete="CASCADE"))
    position: Mapped[int]
    prompt: Mapped[str] = mapped_column(Text)
    choices: Mapped[str] = mapped_column(Text)
    answer: Mapped[int]

    lesson: Mapped[SkillLesson] = relationship(back_populates="questions")
