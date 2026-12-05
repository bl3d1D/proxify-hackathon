from app.domain.lessons import LESSON_COUNT, build_lessons


def test_each_skill_has_ten_lessons_from_basic_to_beginner() -> None:
    lessons = build_lessons("Django", "Python")
    assert len(lessons) == LESSON_COUNT
    assert lessons[0].title == "The basics of Django"
    assert lessons[-1].title == "Beginner Django"
    for lesson in lessons:
        assert 2 <= len(lesson.questions) <= 3
        text = " ".join(lesson.paragraphs)
        for question in lesson.questions:
            correct = question.choices[question.answer]
            assert correct in text
            for index, choice in enumerate(question.choices):
                if index != question.answer:
                    assert choice not in text


def test_a_skill_with_no_parent_stands_on_its_own() -> None:
    ground = build_lessons("Python", None)[6]
    assert ground.title == "Python stands on its own"
    text = " ".join(ground.paragraphs)
    assert "Python starts from its own basics on this path" in text


def test_answer_index_stays_inside_the_choices() -> None:
    for lesson in build_lessons("FastAPI", "Python"):
        for question in lesson.questions:
            assert 0 <= question.answer < len(question.choices)
