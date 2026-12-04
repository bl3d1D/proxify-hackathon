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
