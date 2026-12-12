"""Tests for persisted career path chat panel with AI and deterministic fallback."""

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.agent_service import AgentService, LLMClient


def _register(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "display_name": "Career Tester"},
    )
    assert res.status_code == 201
    data = res.json()
    return data["profile"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_career_chat_multi_turn_ai_and_clear(client: TestClient) -> None:
    captured_turns: list[list[dict[str, str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = request.read().decode("utf-8")
        import json

        data = json.loads(payload)
        captured_turns.append(data["messages"])
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": (
                                "Move React.js from beginner to expert by mastering state "
                                "architecture, testing, and performance profiling."
                            )
                        }
                    }
                ]
            },
        )

    settings = Settings(llm_enabled=True, llm_api_key="test-key", llm_model="gpt-4o-mini")
    http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    profile_id, headers = _register(client, "career-ai@example.com")
    goal = client.post(
        f"/api/profiles/{profile_id}/goals",
        headers=headers,
        json={
            "title": "Upskill React.js",
            "kind": "stack",
            "skills": [{"skill_id": 9, "required_proficiency": "expert"}],
            "starting_skills": [{"skill_id": 9, "proficiency": "beginner"}],
        },
    )
    assert goal.status_code == 201

    first = client.post(
        "/api/career-chat/messages",
        headers=headers,
        json={"message": "Should I move React from junior to expert first?"},
    )
    assert first.status_code == 201
    body = first.json()
    assert body["user_message"]["role"] == "user"
    assert body["assistant_message"]["source"] == "ai"
    assert "React.js" in body["assistant_message"]["content"]
    assert "React.js" in captured_turns[0][0]["content"]

    second = client.post(
        "/api/career-chat/messages",
        headers=headers,
        json={"message": "What project proves expert level?"},
    )
    assert second.status_code == 201
    # Second request includes system prompt + prior 2 turns + new user turn
    assert len(captured_turns[1]) == 4

    history = client.get("/api/career-chat/messages", headers=headers)
    assert history.status_code == 200
    assert len(history.json()["messages"]) == 4

    cleared = client.delete("/api/career-chat/messages", headers=headers)
    assert cleared.status_code == 204
    assert client.get("/api/career-chat/messages", headers=headers).json()["messages"] == []


def test_career_chat_fallback_and_account_isolation(client: TestClient) -> None:
    profile_id, first_headers = _register(client, "career-a@example.com")
    _other_id, second_headers = _register(client, "career-b@example.com")

    client.post(
        f"/api/profiles/{profile_id}/goals",
        headers=first_headers,
        json={
            "title": "Learn Django",
            "kind": "stack",
            "skills": [{"skill_id": 57, "required_proficiency": "beginner"}],
            "starting_skills": [{"skill_id": 9, "proficiency": "beginner"}],
        },
    )

    reply = client.post(
        "/api/career-chat/messages",
        headers=first_headers,
        json={"message": "How do I upskill from junior to expert?", "simulate_failure": True},
    )
    assert reply.status_code == 201
    assistant = reply.json()["assistant_message"]
    assert assistant["source"] == "fallback"
    assert "React.js" in assistant["content"]
    assert "Simulated LLM failure" in assistant["fallback_reason"]

    other_history = client.get("/api/career-chat/messages", headers=second_headers)
    assert other_history.status_code == 200
    assert other_history.json()["messages"] == []
