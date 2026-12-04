from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.factory import create_app


def _profile(name: str = "Ada", weekly_minutes: int = 300) -> dict[str, object]:
    return {"display_name": name, "weekly_minutes": weekly_minutes}


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create(client: TestClient, name: str = "Ada", weekly_minutes: int = 300) -> dict[str, object]:
    email = "".join(character for character in name.lower() if character.isalnum()) or "user"
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"{email}@example.com",
            "password": "correct-horse",
            "display_name": name,
            "weekly_minutes": weekly_minutes,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["access_token"], str)
    assert body["access_token"]
    assert "password" not in body
    profile = body["profile"]
    profile["access_token"] = body["access_token"]
    return profile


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
    created = _create(client, "  Ada Lovelace  ")
    assert created["display_name"] == "Ada Lovelace"
    assert created["weekly_minutes"] == 300
    assert created["skills"] == []
    headers = _headers(str(created["access_token"]))

    fetched = client.get(f"/api/profiles/{created['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]
    assert "access_token" not in fetched.json()

    updated = client.patch(
        f"/api/profiles/{created['id']}",
        headers=headers,
        json=_profile("Ada", 120),
    )
    assert updated.status_code == 200
    assert updated.json()["weekly_minutes"] == 120
    assert "access_token" not in updated.json()


def test_a_profile_cannot_be_listed_or_opened_with_another_key(client: TestClient) -> None:
    first = _create(client, "Ada")
    second = _create(client, "Grace")
    first_headers = _headers(str(first["access_token"]))
    second_headers = _headers(str(second["access_token"]))

    denied = client.get(f"/api/profiles/{first['id']}", headers=second_headers)
    assert denied.status_code == 404
    assert "Ada" not in denied.text

    missing_key = client.get(f"/api/profiles/{first['id']}")
    assert missing_key.status_code == 401
    assert "Ada" not in missing_key.text

    wrong_patch = client.patch(
        f"/api/profiles/{first['id']}",
        headers=second_headers,
        json=_profile("Stolen", 60),
    )
    assert wrong_patch.status_code == 404
    unchanged = client.get(f"/api/profiles/{first['id']}", headers=first_headers)
    assert unchanged.json()["display_name"] == "Ada"

    directory = client.get("/api/profiles")
    assert directory.status_code == 404
    assert "Ada" not in directory.text
    assert "Grace" not in directory.text


def test_profile_validation_and_missing_profile(client: TestClient) -> None:
    blank = {
        "email": "ada@example.com",
        "password": "correct-horse",
        "display_name": " ",
        "weekly_minutes": 300,
    }
    short_week = {
        "email": "ada@example.com",
        "password": "correct-horse",
        "display_name": "Ada",
        "weekly_minutes": 10,
    }
    assert client.post("/api/auth/register", json=blank).status_code == 422
    assert client.post("/api/auth/register", json=short_week).status_code == 422
    assert client.get("/api/profiles/999", headers=_headers("not-a-real-key")).status_code == 401


def test_catalog_skill_lifecycle(client: TestClient) -> None:
    created = _create(client)
    profile_id = created["id"]
    headers = _headers(str(created["access_token"]))

    added = client.post(
        f"/api/profiles/{profile_id}/skills",
        headers=headers,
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
        headers=headers,
        json={"skill_id": 9, "proficiency": "beginner", "years_experience": 1},
    )
    assert duplicate.status_code == 409

    unknown = client.post(
        f"/api/profiles/{profile_id}/skills",
        headers=headers,
        json={"skill_id": 999999, "proficiency": "beginner", "years_experience": 1},
    )
    assert unknown.status_code == 422

    both = client.post(
        f"/api/profiles/{profile_id}/skills",
        headers=headers,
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
        headers=headers,
        json={"proficiency": "expert", "years_experience": 5},
    )
    assert changed.status_code == 200
    assert changed.json()["proficiency"] == "expert"

    removed = client.delete(f"/api/profiles/{profile_id}/skills/{row['id']}", headers=headers)
    assert removed.status_code == 204
    assert client.get(f"/api/profiles/{profile_id}", headers=headers).json()["skills"] == []
    missing = client.delete(f"/api/profiles/{profile_id}/skills/{row['id']}", headers=headers)
    assert missing.status_code == 404


def test_custom_skill_is_stored_without_a_catalog_id(client: TestClient) -> None:
    created = _create(client)
    headers = _headers(str(created["access_token"]))
    added = client.post(
        f"/api/profiles/{created['id']}/skills",
        headers=headers,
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
        f"/api/profiles/{created['id']}/skills",
        headers=headers,
        json={"custom_name": "Pydantic", "proficiency": "beginner", "years_experience": 0},
    )
    assert again.status_code == 409


def test_startup_creates_a_missing_database_directory(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "nested" / "metamorphosis.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    get_settings.cache_clear()
    create_app()
    assert database_path.is_file()
    get_settings.cache_clear()


def test_skill_on_another_profile_is_not_found(client: TestClient) -> None:
    first = _create(client, "First")
    second = _create(client, "Second")
    first_headers = _headers(str(first["access_token"]))
    second_headers = _headers(str(second["access_token"]))
    row_id = client.post(
        f"/api/profiles/{first['id']}/skills",
        headers=first_headers,
        json={"skill_id": 75, "proficiency": "advanced", "years_experience": 3},
    ).json()["id"]

    response = client.patch(
        f"/api/profiles/{second['id']}/skills/{row_id}",
        headers=second_headers,
        json={"proficiency": "beginner", "years_experience": 1},
    )
    assert response.status_code == 404
    stolen = client.patch(
        f"/api/profiles/{first['id']}/skills/{row_id}",
        headers=second_headers,
        json={"proficiency": "beginner", "years_experience": 1},
    )
    assert stolen.status_code == 404
    kept = client.get(f"/api/profiles/{first['id']}", headers=first_headers)
    assert kept.json()["skills"][0]["proficiency"] == "advanced"
