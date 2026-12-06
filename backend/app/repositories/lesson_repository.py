"""Read and replace the stored lessons for one skill."""

import json

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.domain.lessons import Lesson, LessonQuestion
from app.models.lesson import SkillLesson, SkillLessonQuestion


class LessonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, skill_id: int | None, custom_name: str | None) -> list[Lesson]:
        statement = (
            select(SkillLesson)
            .options(selectinload(SkillLesson.questions))
            .order_by(SkillLesson.number)
        )
        if skill_id is not None:
            statement = statement.where(SkillLesson.skill_id == skill_id)
        else:
            statement = statement.where(SkillLesson.custom_name == custom_name)
        return [_to_lesson(row) for row in self._session.scalars(statement)]

    def replace(
        self,
        skill_id: int | None,
        custom_name: str | None,
        lessons: list[Lesson],
    ) -> None:
        if skill_id is not None:
            self._session.execute(delete(SkillLesson).where(SkillLesson.skill_id == skill_id))
        else:
            self._session.execute(
                delete(SkillLesson).where(SkillLesson.custom_name == custom_name)
            )
        self._session.flush()
        for lesson in lessons:
            row = SkillLesson(
                skill_id=skill_id,
                custom_name=custom_name,
                number=lesson.number,
                title=lesson.title,
                paragraphs=json.dumps(lesson.paragraphs),
            )
            row.questions = [
                SkillLessonQuestion(
                    position=index,
                    prompt=question.prompt,
                    choices=json.dumps(question.choices),
                    answer=question.answer,
                )
                for index, question in enumerate(lesson.questions, start=1)
            ]
            self._session.add(row)
        self._session.flush()


def _to_lesson(row: SkillLesson) -> Lesson:
    paragraphs = json.loads(row.paragraphs)
    questions = [
        LessonQuestion(question.prompt, json.loads(question.choices), question.answer)
        for question in row.questions
    ]
    return Lesson(row.number, row.title, paragraphs, questions)
