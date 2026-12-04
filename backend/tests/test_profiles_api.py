from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.factory import create_app


def _profile(name: str = "Ada", weekly_minutes: int = 300) -> dict[str, object]:
    return {"display_name": name, "weekly_minutes": weekly_minutes}


def test_health_reports_the_copied_catalog(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["product"] == "Metamorphosis AI"
    assert body["catalog_skills"] == 100


def test_skill_list_preserves_parent_links(client: TestClient) -> None:
    response = client.get("/api/skills")
    assert response.status_code == 200
    skills = {skill["id"]: skill for skill in response.json()}
    assert skills[430] == {"id": 430, "name": "FastAPI", "parent_id": 75}
    assert skills[181]["parent_id"] == 26
    assert skills[1319]["parent_id"] is None

    presets = client.get("/api/skill-presets")
    assert presets.status_code == 200
    python_api = next(preset for preset in presets.json() if preset["id"] == "python-api")
    assert python_api["skill_ids"] == [75, 430, 377, 92]


def test_create_get_and_update_profile(client: TestClient) -> None:
    created = client.post("/api/profiles", json=_profile("  Ada Lovelace  "))
    assert created.status_code == 201
    profile = created.json()
    assert profile["display_name"] == "Ada Lovelace"
    assert profile["weekly_minutes"] == 300
    assert profile["skills"] == []

    fetched = client.get(f"/api/profiles/{profile['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == profile["id"]

    updated = client.patch(
        f"/api/profiles/{profile['id']}",
        json=_profile("Ada", 120),
    )
    assert updated.status_code == 200
    assert updated.json()["weekly_minutes"] == 120

    listed = client.get("/api/profiles")
    assert listed.status_code == 200
    assert listed.json() == [
        {"id": profile["id"], "display_name": "Ada", "weekly_minutes": 120, "skill_count": 0}
    ]


def test_profile_validation_and_missing_profile(client: TestClient) -> None:
    assert client.post("/api/profiles", json=_profile(" ", 300)).status_code == 422
    assert client.post("/api/profiles", json=_profile("Ada", 10)).status_code == 422
    assert client.get("/api/profiles/999").status_code == 404


def test_catalog_skill_lifecycle(client: TestClient) -> None:
    profile_id = client.post("/api/profiles", json=_profile()).json()["id"]

    added = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={
            "skill_id": 9,
            "custom_name": None,
            "proficiency": "advanced",
            "years_experience": 4,
        },
    )
    assert added.status_code == 201
    row = added.json()
    assert row["skill_name"] == "React.js"
    assert row["skill_id"] == 9
    assert row["custom_name"] is None

    duplicate = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={"skill_id": 9, "proficiency": "beginner", "years_experience": 1},
    )
    assert duplicate.status_code == 409

    unknown = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={"skill_id": 999999, "proficiency": "beginner", "years_experience": 1},
    )
    assert unknown.status_code == 422

    both = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={
            "skill_id": 75,
            "custom_name": "Python",
            "proficiency": "beginner",
            "years_experience": 1,
        },
    )
    assert both.status_code == 422

    changed = client.patch(
        f"/api/profiles/{profile_id}/skills/{row['id']}",
        json={"proficiency": "expert", "years_experience": 5},
    )
    assert changed.status_code == 200
    assert changed.json()["proficiency"] == "expert"

    removed = client.delete(f"/api/profiles/{profile_id}/skills/{row['id']}")
    assert removed.status_code == 204
    assert client.get(f"/api/profiles/{profile_id}").json()["skills"] == []
    assert client.delete(f"/api/profiles/{profile_id}/skills/{row['id']}").status_code == 404


def test_custom_skill_is_stored_without_a_catalog_id(client: TestClient) -> None:
    profile_id = client.post("/api/profiles", json=_profile()).json()["id"]
    added = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={
            "custom_name": "  Pydantic  ",
            "proficiency": "intermediate",
            "years_experience": 0.5,
        },
    )
    assert added.status_code == 201
    body = added.json()
    assert body["skill_id"] is None
    assert body["skill_name"] is None
    assert body["custom_name"] == "Pydantic"

    again = client.post(
        f"/api/profiles/{profile_id}/skills",
        json={"custom_name": "Pydantic", "proficiency": "beginner", "years_experience": 0},
    )
    assert again.status_code == 409

    listed = client.get("/api/profiles").json()
    assert listed[0]["skill_count"] == 1


def test_startup_creates_a_missing_database_directory(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "nested" / "metamorphosis.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    get_settings.cache_clear()
    create_app()
    assert database_path.is_file()
    get_settings.cache_clear()


def test_skill_on_another_profile_is_not_found(client: TestClient) -> None:
    first = client.post("/api/profiles", json=_profile("First")).json()["id"]
    second = client.post("/api/profiles", json=_profile("Second")).json()["id"]
    row_id = client.post(
        f"/api/profiles/{first}/skills",
        json={"skill_id": 75, "proficiency": "advanced", "years_experience": 3},
    ).json()["id"]

    response = client.patch(
        f"/api/profiles/{second}/skills/{row_id}",
        json={"proficiency": "beginner", "years_experience": 1},
    )
    assert response.status_code == 404
    assert client.get(f"/api/profiles/{first}").json()["skills"][0]["proficiency"] == "advanced"
