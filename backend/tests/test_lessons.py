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


def test_java_and_python_lesson_one_teach_printing_types_and_loops() -> None:
    java_one = build_lessons("Java", None)[0]
    java_text = " ".join(java_one.paragraphs)
    assert "System.out.println" in java_text
    assert "int, double, boolean, and String" in java_text
    assert "for and while loops" in java_text

    py_one = build_lessons("Python", None)[0]
    py_text = " ".join(py_one.paragraphs)
    assert "print(" in py_text
    assert "int, float, bool, str, list, and dict" in py_text
    assert "for loops" in py_text
