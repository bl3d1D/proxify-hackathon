"""Tests for goal-title skill derivation and profile strength radar API."""

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "display_name": "Radar Tester"},
    )
    assert res.status_code == 201
    data = res.json()
    return data["profile"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_devops_role_title_derives_docker_kubernetes_github_actions(client: TestClient) -> None:
    profile_id, headers = _register(client, "devops-role@example.com")
    goal = client.post(
        f"/api/profiles/{profile_id}/goals",
        headers=headers,
        json={
            "title": "Become a DevOps Engineer",
            "kind": "role",
            "description": "",
            "skills": [],
            "starting_skills": [],
        },
    )
    assert goal.status_code == 201
    names = {item["name"] for item in goal.json()["skills"]}
    assert {"Docker", "Kubernetes", "GitHub Actions"}.issubset(names)

    gap = client.post(f"/api/goals/{goal.json()['id']}/gap-analysis", headers=headers)
    assert gap.status_code == 201
    missing_names = {item["name"] for item in gap.json()["missing"]}
    assert {"Docker", "Kubernetes", "GitHub Actions"}.issubset(missing_names)


def test_profile_strength_radar_scores_domains(client: TestClient) -> None:
    profile_id, headers = _register(client, "strength-radar@example.com")
    seed_skills = (
        (9, "expert"),
        (26, "advanced"),
        (13, "intermediate"),
        (75, "advanced"),
    )
    for skill_id, level in seed_skills:
        res = client.post(
            f"/api/profiles/{profile_id}/skills",
            headers=headers,
            json={"skill_id": skill_id, "proficiency": level, "years_experience": 2},
        )
        assert res.status_code == 201

    radar = client.get(f"/api/profiles/{profile_id}/strength", headers=headers)
    assert radar.status_code == 200
    axes = {axis["domain"]: axis for axis in radar.json()["axes"]}
    expected_domains = {"Frontend", "Backend", "DevOps", "Data & AI", "Mobile", "QA & Testing"}
    assert set(axes.keys()) == expected_domains
    assert axes["Frontend"]["score"] > 0
    assert "React.js" in axes["Frontend"]["matched_skills"]
    assert axes["DevOps"]["score"] > 0
    assert "Docker" in axes["DevOps"]["matched_skills"]
    assert axes["Backend"]["score"] > 0
    assert axes["Mobile"]["score"] == 0
