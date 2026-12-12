from fastapi.testclient import TestClient


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create(client: TestClient, name: str) -> dict[str, object]:
    email = "".join(character for character in name.lower() if character.isalnum()) or "user"
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"{email}@example.com",
            "password": "correct-horse",
            "display_name": name,
            "weekly_minutes": 300,
        },
    )
    assert response.status_code == 201
    body = response.json()
    profile = body["profile"]
    profile["access_token"] = body["access_token"]
    return profile


def _goal(
    client: TestClient,
    profile: dict[str, object],
    skills: list[dict[str, object]],
    starting: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    response = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=_headers(str(profile["access_token"])),
        json={
            "title": "Learn the next stack",
            "kind": "project",
            "description": "",
            "skills": skills,
            "starting_skills": starting or [],
        },
    )
    assert response.status_code == 201
    return response.json()


def _analyze(client: TestClient, profile: dict[str, object], goal_id: int) -> dict[str, object]:
    response = client.post(
        f"/api/goals/{goal_id}/gap-analysis",
        headers=_headers(str(profile["access_token"])),
    )
    assert response.status_code == 201
    return response.json()


def test_django_schedule_puts_python_first(client: TestClient) -> None:
    profile = _create(client, "Ada Path")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(
        client,
        profile,
        [{"skill_id": 57, "required_proficiency": "beginner"}],
    )
    _analyze(client, profile, int(goal["id"]))

    created = client.post(f"/api/goals/{goal['id']}/learning-paths", headers=headers)
    assert created.status_code == 201
    path = created.json()
    assert path["ai_status"] == "fallback"
    assert path["weekly_minutes"] == 300
    assert [step["title"] for step in path["steps"]] == ["Python", "Django"]
    python, django = path["steps"]
    assert python["estimated_minutes"] == 90
    assert python["transfer"] == "prerequisite"
    assert django["prerequisite_step_ids"] == [python["id"]]
    assert python["scheduled_start"] == django["scheduled_start"]
    assert path["total_estimated_minutes"] == 180

    blocked = client.post(f"/api/learning-steps/{django['id']}/complete", headers=headers)
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "Finish Python first."

    started = client.post(f"/api/learning-steps/{python['id']}/start", headers=headers)
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    done = client.post(f"/api/learning-steps/{python['id']}/complete", headers=headers)
    assert done.status_code == 200

    nxt = client.get(f"/api/learning-paths/{path['id']}/next", headers=headers)
    assert nxt.status_code == 200
    assert nxt.json()["title"] == "Django"
    finished = client.post(f"/api/learning-steps/{django['id']}/complete", headers=headers)
    assert finished.status_code == 200
    assert client.get(f"/api/learning-paths/{path['id']}/next", headers=headers).status_code == 404

    other = _create(client, "Grace Path")
    hidden = client.get(
        f"/api/learning-paths/{path['id']}",
        headers=_headers(str(other["access_token"])),
    )
    assert hidden.status_code == 404


def test_siblings_do_not_block_each_other(client: TestClient) -> None:
    profile = _create(client, "Lin Path")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(
        client,
        profile,
        [
            {"skill_id": 430, "required_proficiency": "beginner"},
            {"skill_id": 57, "required_proficiency": "beginner"},
        ],
        [{"skill_id": 75, "proficiency": "intermediate"}],
    )
    _analyze(client, profile, int(goal["id"]))
    path = client.post(f"/api/goals/{goal['id']}/learning-paths", headers=headers).json()
    assert [step["title"] for step in path["steps"]] == ["FastAPI", "Django"]
    assert path["steps"][0]["prerequisite_step_ids"] == []
    assert path["steps"][1]["prerequisite_step_ids"] == []
    done = client.post(f"/api/learning-steps/{path['steps'][1]['id']}/complete", headers=headers)
    assert done.status_code == 200


def test_reschedule_moves_only_the_remaining_steps(client: TestClient) -> None:
    profile = _create(client, "Ida Path")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(
        client,
        profile,
        [{"skill_id": 57, "required_proficiency": "beginner"}],
    )
    _analyze(client, profile, int(goal["id"]))
    path = client.post(f"/api/goals/{goal['id']}/learning-paths", headers=headers).json()
    python, django = path["steps"]
    original = python["scheduled_start"]
    finished = client.post(f"/api/learning-steps/{python['id']}/complete", headers=headers)
    assert finished.status_code == 200

    moved = client.post(
        f"/api/learning-paths/{path['id']}/reschedule",
        headers=headers,
        json={"weekly_minutes": 60, "as_of": "2026-12-05", "missed_days": 2},
    )
    assert moved.status_code == 200
    body = moved.json()
    assert body["weekly_minutes"] == 60
    assert body["steps"][0]["scheduled_start"] == original
    assert body["steps"][0]["status"] == "completed"
    assert body["steps"][1]["scheduled_start"] == "2026-12-07"
    assert body["steps"][1]["title"] == django["title"]

    account = client.get("/api/auth/me", headers=headers)
    assert account.json()["profile"]["weekly_minutes"] == 60
    progress = client.get(f"/api/learning-paths/{path['id']}/progress", headers=headers)
    assert progress.status_code == 200
    report = progress.json()
    assert report["completed"] == 1
    assert report["total"] == 2
    assert report["next_step"]["title"] == "Django"
    assert "1 hour" in report["events"][0]["note"]
    assert "2 missed days" in report["events"][0]["note"]


def test_a_second_goal_does_not_change_the_first_path(client: TestClient) -> None:
    profile = _create(client, "Noor Path")
    headers = _headers(str(profile["access_token"]))
    first = _goal(client, profile, [{"skill_id": 57, "required_proficiency": "beginner"}])
    _analyze(client, profile, int(first["id"]))
    first_path = client.post(f"/api/goals/{first['id']}/learning-paths", headers=headers).json()
    second = _goal(client, profile, [{"skill_id": 181, "required_proficiency": "beginner"}])
    _analyze(client, profile, int(second["id"]))
    second_path = client.post(f"/api/goals/{second['id']}/learning-paths", headers=headers).json()
    assert [step["title"] for step in second_path["steps"]][0] == "JavaScript"
    again = client.get(f"/api/goals/{first['id']}/learning-path", headers=headers)
    assert again.json()["id"] == first_path["id"]
    assert [step["title"] for step in again.json()["steps"]] == ["Python", "Django"]


def test_correct_lesson_answers_count_toward_the_goal(client: TestClient) -> None:
    from app.domain.lessons import build_lessons

    profile = _create(client, "Mia Path")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(client, profile, [{"skill_id": 57, "required_proficiency": "beginner"}])
    _analyze(client, profile, int(goal["id"]))
    path = client.post(f"/api/goals/{goal['id']}/learning-paths", headers=headers).json()
    python, django = path["steps"]

    blocked = client.get(f"/api/learning-steps/{django['id']}/lessons", headers=headers)
    assert blocked.status_code == 409

    opened = client.get(f"/api/learning-steps/{python['id']}/lessons", headers=headers)
    assert opened.status_code == 200
    body = opened.json()
    assert body["skill"] == "Python"
    assert len(body["lessons"]) == 10
    assert body["goal_percent"] == 0
    assert "answer" not in body["lessons"][0]["questions"][0]
    assert body["lessons"][0]["open"] is True
    assert body["lessons"][1]["open"] is False

    lesson = build_lessons("Python", None)[0]
    choices = [0 if question.answer != 0 else 1 for question in lesson.questions]
    wrong = client.post(
        f"/api/learning-steps/{python['id']}/lessons/1",
        headers=headers,
        json={"choices": choices},
    )
    assert wrong.status_code == 200
    assert wrong.json()["learned"] is False
    assert wrong.json()["wrong"]

    right = client.post(
        f"/api/learning-steps/{python['id']}/lessons/1",
        headers=headers,
        json={"choices": [question.answer for question in lesson.questions]},
    )
    assert right.status_code == 200
    assert right.json()["learned"] is True
    assert right.json()["goal_percent"] == 5

    skipped = client.post(
        f"/api/learning-steps/{python['id']}/lessons/3",
        headers=headers,
        json={"choices": [0, 0]},
    )
    assert skipped.status_code == 409

    for number in range(2, 11):
        current = build_lessons("Python", None)[number - 1]
        saved = client.post(
            f"/api/learning-steps/{python['id']}/lessons/{number}",
            headers=headers,
            json={"choices": [question.answer for question in current.questions]},
        )
        assert saved.status_code == 200
        assert saved.json()["learned"] is True

    assert saved.json()["step_completed"] is True
    assert saved.json()["goal_percent"] == 50
    updated_profile = client.get(f"/api/profiles/{profile['id']}", headers=headers).json()
    assert any(skill["skill_name"] == "Python" for skill in updated_profile["skills"])
    progress = client.get(f"/api/learning-paths/{path['id']}/progress", headers=headers)
    report = progress.json()
    assert report["percent"] == 50
    assert report["lessons_learned"] == 10
    assert report["lessons_total"] == 20
    assert report["next_step"]["title"] == "Django"
    opened_next = client.get(f"/api/learning-steps/{django['id']}/lessons", headers=headers)
    assert opened_next.status_code == 200
    assert "Python" in opened_next.json()["lessons"][6]["title"]


def test_schedule_without_a_gap_is_not_found(client: TestClient) -> None:
    profile = _create(client, "Otto Path")
    goal = _goal(client, profile, [{"skill_id": 57, "required_proficiency": "beginner"}])
    response = client.post(
        f"/api/goals/{goal['id']}/learning-paths",
        headers=_headers(str(profile["access_token"])),
    )
    assert response.status_code == 404


def test_path_changes_preserve_completed_steps_and_auto_reschedule(client: TestClient) -> None:
    profile = _create(client, "Mila Change")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(client, profile, [{"skill_id": 57, "required_proficiency": "beginner"}])
    assert client.post(f"/api/goals/{goal['id']}/gap-analysis", headers=headers).status_code == 201
    path = client.post(f"/api/goals/{goal['id']}/learning-paths", headers=headers).json()
    python_step, django_step = path["steps"]

    done = client.post(f"/api/learning-steps/{python_step['id']}/complete", headers=headers)
    assert done.status_code == 200

    added = client.post(
        f"/api/learning-paths/{path['id']}/steps",
        headers=headers,
        json={"skill_id": 13},
    )
    assert added.status_code == 201
    added_steps = added.json()["steps"]
    assert [s["title"] for s in added_steps] == ["Python", "Django", "Docker"]
    assert added_steps[0]["status"] == "completed"

    cannot_remove_done = client.delete(
        f"/api/learning-paths/{path['id']}/steps/{python_step['id']}",
        headers=headers,
    )
    assert cannot_remove_done.status_code == 409

    removed = client.delete(
        f"/api/learning-paths/{path['id']}/steps/{django_step['id']}",
        headers=headers,
    )
    assert removed.status_code == 200
    assert [s["title"] for s in removed.json()["steps"]] == ["Python", "Docker"]
    assert removed.json()["steps"][0]["status"] == "completed"

    updated_profile = client.patch(
        f"/api/profiles/{profile['id']}",
        headers=headers,
        json={"display_name": "Mila Change", "weekly_minutes": 120},
    )
    assert updated_profile.status_code == 200
    refreshed_path = client.get(f"/api/learning-paths/{path['id']}", headers=headers).json()
    assert refreshed_path["weekly_minutes"] == 120
    assert refreshed_path["steps"][0]["status"] == "completed"
