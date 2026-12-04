from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings


def _register(client: TestClient, email: str = "ada@example.com", name: str = "Ada") -> dict:
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "correct-horse",
            "display_name": name,
            "weekly_minutes": 300,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_register_login_and_return_to_the_same_profile(client: TestClient) -> None:
    created = _register(client, email="  Ada@Example.com  ")
    assert created["user"]["email"] == "ada@example.com"
    assert created["profile"]["display_name"] == "Ada"
    assert created["token_type"] == "bearer"
    assert "password_hash" not in created["user"]

    logged_out = client.get("/api/auth/me")
    assert logged_out.status_code == 401

    signed_in = client.post(
        "/api/auth/login",
        json={"email": "ADA@example.com", "password": "correct-horse"},
    )
    assert signed_in.status_code == 200
    body = signed_in.json()
    assert body["profile"]["id"] == created["profile"]["id"]
    assert body["user"]["id"] == created["user"]["id"]

    again = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert again.status_code == 200
    assert again.json()["profile"]["display_name"] == "Ada"
    assert "access_token" not in again.json()


def test_wrong_password_and_unknown_email_look_the_same(client: TestClient) -> None:
    _register(client)
    wrong = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "nope-nope-nope"},
    )
    missing = client.post(
        "/api/auth/login",
        json={"email": "grace@example.com", "password": "correct-horse"},
    )
    assert wrong.status_code == 401
    assert missing.status_code == 401
    assert wrong.json() == missing.json()
    assert "ada@example.com" not in wrong.text


def test_duplicate_email_is_rejected(client: TestClient) -> None:
    _register(client)
    again = client.post(
        "/api/auth/register",
        json={
            "email": "ada@example.com",
            "password": "another-password",
            "display_name": "Someone else",
        },
    )
    assert again.status_code == 409
    assert "Someone else" not in again.text


def test_a_forged_or_expired_token_is_rejected(client: TestClient) -> None:
    created = _register(client)
    profile_id = created["profile"]["id"]
    secret = get_settings().jwt_secret
    expired = jwt.encode(
        {"sub": str(created["user"]["id"]), "exp": datetime.now(UTC) - timedelta(minutes=5)},
        secret,
        algorithm="HS256",
    )
    forged = jwt.encode(
        {"sub": str(created["user"]["id"])},
        "a-different-secret-that-is-long-enough",
        algorithm="HS256",
    )
    for token in (expired, forged):
        response = client.get(
            f"/api/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 401
        assert "Ada" not in response.text


def test_short_password_and_bad_email_are_rejected(client: TestClient) -> None:
    short = client.post(
        "/api/auth/register",
        json={"email": "ada@example.com", "password": "short", "display_name": "Ada"},
    )
    bad_email = client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "correct-horse", "display_name": "Ada"},
    )
    assert short.status_code == 422
    assert bad_email.status_code == 422


def test_account_settings_change_name_email_and_password(client: TestClient) -> None:
    created = _register(client)
    headers = {"Authorization": f"Bearer {created['access_token']}"}

    renamed = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"display_name": "Ada Lovelace"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["profile"]["display_name"] == "Ada Lovelace"
    assert renamed.json()["user"]["email"] == "ada@example.com"

    missing_password = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"email": "ada.lovelace@example.com"},
    )
    assert missing_password.status_code == 422

    wrong_password = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"email": "ada.lovelace@example.com", "current_password": "nope-nope"},
    )
    assert wrong_password.status_code == 401

    updated = client.patch(
        "/api/auth/me",
        headers=headers,
        json={
            "email": "ada.lovelace@example.com",
            "current_password": "correct-horse",
            "new_password": "a-new-secret",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["user"]["email"] == "ada.lovelace@example.com"
    assert "password" not in updated.json()["user"]

    old_login = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "correct-horse"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/auth/login",
        json={"email": "ada.lovelace@example.com", "password": "a-new-secret"},
    )
    assert new_login.status_code == 200
    assert new_login.json()["profile"]["display_name"] == "Ada Lovelace"

    other = _register(client, email="grace@example.com", name="Grace")
    taken = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"email": "grace@example.com", "current_password": "a-new-secret"},
    )
    assert taken.status_code == 409
    assert other["user"]["email"] == "grace@example.com"
