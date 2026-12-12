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


def _goal(client: TestClient, profile: dict[str, object], skill_id: int = 181) -> dict[str, object]:
    response = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=_headers(str(profile["access_token"])),
        json={
            "title": "Move to Angular",
            "kind": "stack",
            "description": "A new interface stack.",
            "skills": [{"skill_id": skill_id, "required_proficiency": "beginner"}],
        },
    )
    assert response.status_code == 201
    return response.json()


def test_react_gap_can_remove_a_skill(client: TestClient) -> None:
    profile = _create(client, "Ada Gap")
    headers = _headers(str(profile["access_token"]))
    added = client.post(
        f"/api/profiles/{profile['id']}/skills",
        headers=headers,
        json={"skill_id": 9, "proficiency": "intermediate", "years_experience": 2},
    )
    assert added.status_code == 201

    goal = _goal(client, profile)
    assert goal["skills"] == [
        {
            "skill_id": 181,
            "name": "Angular",
            "custom_name": None,
            "required_proficiency": "beginner",
        }
    ]

    analysis = client.post(f"/api/goals/{goal['id']}/gap-analysis", headers=headers)
    assert analysis.status_code == 201
    body = analysis.json()
    assert body["source"] == "deterministic"
    assert body["fresh"] is True
    missing = [item["name"] for item in body["missing"]]
    assert missing == ["JavaScript", "TypeScript", "Angular"]
    angular = next(item for item in body["missing"] if item["skill_id"] == 181)
    assert angular["transfer"] == "related"
    assert body["transferable"] == [angular]
    assert body["unrelated"] == []
    assert body["skip"] == []

    removed = client.delete(
        f"/api/gap-analyses/{body['id']}/skills/7",
        headers=headers,
    )
    assert removed.status_code == 200
    assert [item["name"] for item in removed.json()["missing"]] == ["TypeScript", "Angular"]


def test_python_is_unrelated_to_javascript(client: TestClient) -> None:
    profile = _create(client, "Grace Gap")
    headers = _headers(str(profile["access_token"]))
    client.post(
        f"/api/profiles/{profile['id']}/skills",
        headers=headers,
        json={"skill_id": 7, "proficiency": "expert", "years_experience": 4},
    )
    goal = _goal(client, profile, skill_id=75)
    analysis = client.post(f"/api/goals/{goal['id']}/gap-analysis", headers=headers)
    assert analysis.status_code == 201
    body = analysis.json()
    assert [item["name"] for item in body["missing"]] == ["Python"]
    assert body["unrelated"][0]["transfer"] == "unrelated"
    assert "JavaScript" in body["unrelated"][0]["reason"]


def test_another_account_cannot_read_the_goal(client: TestClient) -> None:
    owner = _create(client, "Owner Gap")
    goal = _goal(client, owner)
    other = _create(client, "Other Gap")
    response = client.get(
        f"/api/goals/{goal['id']}/gap-analysis",
        headers=_headers(str(other["access_token"])),
    )
    assert response.status_code == 404
    assert "Move to Angular" not in response.text
    assert "Owner" not in response.text

    listed = client.get(
        f"/api/profiles/{owner['id']}/goals",
        headers=_headers(str(other["access_token"])),
    )
    assert listed.status_code == 404


def test_missing_token_is_rejected(client: TestClient) -> None:
    profile = _create(client, "No Token Gap")
    goal = _goal(client, profile)
    response = client.post(f"/api/goals/{goal['id']}/gap-analysis")
    assert response.status_code == 401


def test_a_stack_is_one_catalog_skill(client: TestClient) -> None:
    profile = _create(client, "Stack Gap")
    headers = _headers(str(profile["access_token"]))
    response = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=headers,
        json={
            "title": "Two stacks",
            "kind": "stack",
            "skills": [
                {"skill_id": 181, "required_proficiency": "beginner"},
                {"skill_id": 75, "required_proficiency": "beginner"},
            ],
        },
    )
    assert response.status_code == 422


def test_each_goal_keeps_the_stack_it_started_from(client: TestClient) -> None:
    profile = _create(client, "Separate Goals")
    headers = _headers(str(profile["access_token"]))
    client.post(
        f"/api/profiles/{profile['id']}/skills",
        headers=headers,
        json={"skill_id": 75, "proficiency": "expert", "years_experience": 5},
    )
    first = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=headers,
        json={
            "title": "Learn Angular",
            "kind": "stack",
            "skills": [{"skill_id": 181, "required_proficiency": "beginner"}],
            "starting_skills": [{"skill_id": 9, "proficiency": "intermediate"}],
        },
    )
    assert first.status_code == 201
    assert first.json()["starting_skills"] == [
        {
            "skill_id": 9,
            "name": "React.js",
            "custom_name": None,
            "proficiency": "intermediate",
        }
    ]
    first_gap = client.post(f"/api/goals/{first.json()['id']}/gap-analysis", headers=headers)
    assert first_gap.status_code == 201
    angular = next(item for item in first_gap.json()["missing"] if item["name"] == "Angular")
    assert angular["transfer"] == "related"
    assert "React.js" in angular["reason"]

    second = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=headers,
        json={
            "title": "Learn Django",
            "kind": "stack",
            "skills": [{"skill_id": 57, "required_proficiency": "beginner"}],
            "starting_skills": [{"skill_id": 7, "proficiency": "beginner"}],
        },
    )
    assert second.status_code == 201
    second_gap = client.post(f"/api/goals/{second.json()['id']}/gap-analysis", headers=headers)
    assert second_gap.status_code == 201
    assert [item["name"] for item in second_gap.json()["missing"]] == ["Python", "Django"]
    assert second_gap.json()["missing"][-1]["transfer"] == "unrelated"

    latest = client.get(f"/api/goals/{first.json()['id']}/gap-analysis", headers=headers)
    angular = next(item for item in latest.json()["missing"] if item["name"] == "Angular")
    assert angular["transfer"] == "related"
    assert latest.json()["fresh"] is True


def test_rerun_uses_the_profile_as_it_is_now(client: TestClient) -> None:
    profile = _create(client, "Rerun Gap")
    headers = _headers(str(profile["access_token"]))
    goal = _goal(client, profile)
    first = client.post(f"/api/goals/{goal['id']}/gap-analysis", headers=headers)
    assert [item["name"] for item in first.json()["missing"]] == [
        "JavaScript",
        "TypeScript",
        "Angular",
    ]

    client.post(
        f"/api/profiles/{profile['id']}/skills",
        headers=headers,
        json={"skill_id": 7, "proficiency": "beginner", "years_experience": 3},
    )
    latest = client.get(f"/api/goals/{goal['id']}/gap-analysis", headers=headers)
    assert latest.json()["fresh"] is False

    second = client.post(f"/api/goals/{goal['id']}/gap-analysis", headers=headers)
    body = second.json()
    assert body["fresh"] is True
    assert [item["name"] for item in body["missing"]] == ["TypeScript", "Angular"]
    assert body["missing"][-1]["transfer"] == "direct_foundation"
    assert body["missing"][-1]["hops"] == 2


def test_remove_custom_skill_from_gap_analysis(client: TestClient) -> None:
    profile = _create(client, "Custom Gap")
    headers = _headers(str(profile["access_token"]))
    goal = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=headers,
        json={
            "title": "Learn HTMX",
            "kind": "project",
            "skills": [
                {"skill_id": 75, "required_proficiency": "beginner"},
                {"custom_name": "HTMX", "required_proficiency": "beginner"},
            ],
            "starting_skills": [{"skill_id": 7, "proficiency": "intermediate"}],
        },
    )
    assert goal.status_code == 201
    analysis = client.post(f"/api/goals/{goal.json()['id']}/gap-analysis", headers=headers).json()
    assert [item["name"] for item in analysis["missing"]] == ["Python", "HTMX"]

    removed = client.delete(
        f"/api/gap-analyses/{analysis['id']}/custom-skills",
        params={"name": "HTMX"},
        headers=headers,
    )
    assert removed.status_code == 200
    assert [item["name"] for item in removed.json()["missing"]] == ["Python"]


def test_upskill_check_detects_skills_below_expert(client: TestClient) -> None:
    profile = _create(client, "Upskill Dev")
    headers = _headers(str(profile["access_token"]))
    goal = client.post(
        f"/api/profiles/{profile['id']}/goals",
        headers=headers,
        json={
            "title": "Learn Django",
            "kind": "stack",
            "skills": [{"skill_id": 57, "required_proficiency": "beginner"}],
            "starting_skills": [
                {"skill_id": 9, "proficiency": "beginner"},
                {"skill_id": 7, "proficiency": "expert"},
            ],
        },
    )
    assert goal.status_code == 201

    check = client.get(f"/api/profiles/{profile['id']}/upskill-check", headers=headers)
    assert check.status_code == 200
    body = check.json()
    assert body["checked_skills"] == 2
    assert len(body["suggestions"]) == 1
    react = body["suggestions"][0]
    assert react["name"] == "React.js"
    assert react["current_proficiency"] == "beginner"
    assert react["next_proficiency"] == "intermediate"
    assert react["target_proficiency"] == "expert"
    assert react["levels_to_expert"] == 3
    assert react["has_active_goal"] is False
