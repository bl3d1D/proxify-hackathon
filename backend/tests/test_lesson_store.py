from sqlalchemy import create_engine, text

from app.core.config import get_settings


def test_every_catalog_skill_has_ten_stored_lessons(client) -> None:
    assert client.get("/api/health").status_code == 200
    engine = create_engine(get_settings().database_url)
    with engine.connect() as connection:
        missing = connection.execute(
            text(
                """
                SELECT skills.id
                FROM skills
                LEFT JOIN skill_lessons
                  ON skill_lessons.skill_id = skills.id
                GROUP BY skills.id
                HAVING COUNT(skill_lessons.id) != 10
                """
            )
        ).all()
        thin = connection.execute(
            text(
                """
                SELECT skill_lessons.id
                FROM skill_lessons
                LEFT JOIN skill_lesson_questions
                  ON skill_lesson_questions.lesson_id = skill_lessons.id
                GROUP BY skill_lessons.id
                HAVING COUNT(skill_lesson_questions.id) < 2
                   OR COUNT(skill_lesson_questions.id) > 3
                """
            )
        ).all()
        django = connection.execute(
            text(
                """
                SELECT title
                FROM skill_lessons
                WHERE skill_id = 57 AND number = 7
                """
            )
        ).scalar_one()
    assert missing == []
    assert thin == []
    assert django == "How Django uses Python"
