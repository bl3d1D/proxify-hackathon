"""Tests for the LLM agent, catalog critic verification, and deterministic fallback."""

import json

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.agent_service import AgentService, LLMClient, WebSearchClient


def _register(client: TestClient, email: str = "agent@example.com") -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "display_name": "Agent Tester"},
    )
    assert res.status_code == 201
    data = res.json()
    return data["profile"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def _create_goal_and_gap(client: TestClient, profile_id: int, headers: dict[str, str]) -> int:
    goal = client.post(
        f"/api/profiles/{profile_id}/goals",
        headers=headers,
        json={
            "title": "Learn FastAPI",
            "kind": "stack",
            "description": "Build a Python backend from a JavaScript background",
            "skills": [{"skill_id": 430, "required_proficiency": "beginner"}],
            "starting_skills": [{"skill_id": 7, "proficiency": "advanced"}],
        },
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    gap = client.post(f"/api/goals/{goal_id}/gap-analysis", headers=headers)
    assert gap.status_code == 201
    return goal_id


def test_settings_default_to_local_open_source_and_allow_custom_env() -> None:
    local = Settings(llm_enabled=True, llm_api_key="", llm_base_url="", llm_model="")
    assert local.llm_provider_mode == "local_open_source"
    assert local.resolved_llm_base_url == "http://127.0.0.1:11434/v1"
    assert local.resolved_llm_model == "qwen2.5:7b"

    custom = Settings(
        llm_enabled=True,
        llm_api_key="test-key",
        llm_base_url="https://api.groq.com/openai/v1/",
        llm_model="llama-3.3-70b-versatile",
    )
    assert custom.llm_provider_mode == "custom_api"
    assert custom.resolved_llm_base_url == "https://api.groq.com/openai/v1"
    assert custom.resolved_llm_model == "llama-3.3-70b-versatile"


def test_agent_enriches_path_and_critic_verifies(client: TestClient) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "steps": [
                                    {
                                        "name": "Python",
                                        "objectives": [
                                            "Map JavaScript async/await to Python functions",
                                            "Use type hints and virtualenvs",
                                        ],
                                        "exercise": "Write a typed CLI parser in Python.",
                                    },
                                    {
                                        "name": "FastAPI",
                                        "objectives": [
                                            "Define Pydantic request models",
                                            "Build a CRUD router with dependency injection",
                                        ],
                                        "exercise": "Create a two-route FastAPI service.",
                                    },
                                ]
                            }
                        )
                    }
                }
            ]
        }
        return httpx.Response(200, json=body)

    settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
    http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    profile_id, headers = _register(client, "ai-ok@example.com")
    goal_id = _create_goal_and_gap(client, profile_id, headers)

    res = client.post(f"/api/goals/{goal_id}/learning-paths", headers=headers)
    assert res.status_code == 201
    path = res.json()
    assert path["ai_status"] == "ready"
    assert path["fallback_reason"] == ""
    assert "Critic verified 2 steps" in path["critic_document"]
    assert path["steps"][0]["title"] == "Python"
    assert "type hints" in path["steps"][0]["objectives"][1].lower()
    assert "FastAPI service" in path["steps"][1]["exercise"]


def test_critic_rejects_hallucinated_skill_and_falls_back(client: TestClient) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "steps": [
                                    {
                                        "name": "Ruby",
                                        "objectives": ["Learn Ruby"],
                                        "exercise": "Print hello",
                                    },
                                    {
                                        "name": "FastAPI",
                                        "objectives": ["Learn FastAPI"],
                                        "exercise": "Build API",
                                    },
                                ]
                            }
                        )
                    }
                }
            ]
        }
        return httpx.Response(200, json=body)

    settings = Settings(llm_enabled=True, llm_api_key="")
    http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    profile_id, headers = _register(client, "critic-fail@example.com")
    goal_id = _create_goal_and_gap(client, profile_id, headers)

    res = client.post(f"/api/goals/{goal_id}/learning-paths", headers=headers)
    assert res.status_code == 201
    path = res.json()
    assert path["ai_status"] == "fallback"
    assert "Critic rejected output" in path["fallback_reason"]
    assert len(path["steps"][0]["objectives"]) >= 2
    assert path["steps"][0]["exercise"] != ""


def test_llm_http_failure_and_simulated_failure_fall_back_cleanly(client: TestClient) -> None:
    def failing_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "unavailable"})

    settings = Settings(llm_enabled=True, llm_api_key="test-key")
    http = httpx.Client(transport=httpx.MockTransport(failing_handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    profile_id, headers = _register(client, "fallback@example.com")
    goal_id = _create_goal_and_gap(client, profile_id, headers)

    res = client.post(f"/api/goals/{goal_id}/learning-paths", headers=headers)
    assert res.status_code == 201
    path = res.json()
    assert path["ai_status"] == "fallback"
    assert "HTTP 503" in path["fallback_reason"]

    sim = client.post(
        f"/api/goals/{goal_id}/learning-paths?simulate_failure=true",
        headers=headers,
    )
    assert sim.status_code == 201
    assert sim.json()["ai_status"] == "fallback"
    assert "Simulated LLM failure" in sim.json()["fallback_reason"]


def test_lesson_coach_ai_and_fallback_and_status(client: TestClient) -> None:
    def coach_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": (
                                "In Python, use def and type hints just like TypeScript functions. "
                                "Try writing a small helper that validates a dict."
                            )
                        }
                    }
                ]
            },
        )

    settings = Settings(llm_enabled=True, llm_api_key="secret-should-not-leak", llm_model="gpt-4o")
    http = httpx.Client(transport=httpx.MockTransport(coach_handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    status_res = client.get("/api/agent/status")
    assert status_res.status_code == 200
    assert status_res.json() == {"enabled": True, "provider_mode": "custom_api", "model": "gpt-4o"}
    assert "secret-should-not-leak" not in status_res.text

    profile_id, headers = _register(client, "coach@example.com")
    goal_id = _create_goal_and_gap(client, profile_id, headers)
    path = client.post(
        f"/api/goals/{goal_id}/learning-paths?simulate_failure=true",
        headers=headers,
    ).json()
    step_id = path["steps"][0]["id"]

    reply = client.post(
        f"/api/learning-steps/{step_id}/coach",
        headers=headers,
        json={"question": "How do Python functions compare to JavaScript?", "lesson_number": 1},
    )
    assert reply.status_code == 200
    assert reply.json()["source"] == "ai"
    assert "TypeScript" in reply.json()["answer"]

    fallback_reply = client.post(
        f"/api/learning-steps/{step_id}/coach",
        headers=headers,
        json={"question": "What should I try first?", "simulate_failure": True},
    )
    assert fallback_reply.status_code == 200
    assert fallback_reply.json()["source"] == "fallback"
    assert "Simulated LLM failure" in fallback_reply.json()["fallback_reason"]


def test_career_chat_includes_user_context_and_falls_back(client: TestClient) -> None:
    captured_payloads: list[dict] = []

    def chat_handler(request: httpx.Request) -> httpx.Response:
        captured_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": (
                                "Since you already know JavaScript and want to reach FastAPI, "
                                "finish Python first so async patterns and type hints feel natural."
                            )
                        }
                    }
                ]
            },
        )

    unauth = client.post(
        "/api/agent/chat",
        json={"messages": [{"role": "user", "content": "What should I learn next?"}]},
    )
    assert unauth.status_code == 401

    settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
    http = httpx.Client(transport=httpx.MockTransport(chat_handler))
    client.app.state.agent = AgentService(LLMClient(settings, http_client=http))

    profile_id, headers = _register(client, "career@example.com")
    goal_id = _create_goal_and_gap(client, profile_id, headers)
    client.post(
        f"/api/goals/{goal_id}/learning-paths?simulate_failure=true",
        headers=headers,
    )

    chat_res = client.post(
        "/api/agent/chat",
        headers=headers,
        json={
            "current_route": "/path",
            "messages": [
                {"role": "user", "content": "How should I approach my career transition?"},
                {"role": "assistant", "content": "Start with your Python foundation."},
                {"role": "user", "content": "Why Python before FastAPI?"},
            ],
        },
    )
    assert chat_res.status_code == 200
    data = chat_res.json()
    assert data["source"] == "ai"
    assert data["model"] == "qwen2.5:7b"
    assert "FastAPI" in data["reply"]

    assert len(captured_payloads) == 1
    sent_messages = captured_payloads[0]["messages"]
    assert sent_messages[0]["role"] == "system"
    assert "Learn FastAPI" in sent_messages[0]["content"]
    assert "/path" in sent_messages[0]["content"]
    assert sent_messages[1:] == [
        {"role": "user", "content": "How should I approach my career transition?"},
        {"role": "assistant", "content": "Start with your Python foundation."},
        {"role": "user", "content": "Why Python before FastAPI?"},
    ]

    fallback_res = client.post(
        "/api/agent/chat",
        headers=headers,
        json={
            "messages": [{"role": "user", "content": "What is my next step?"}],
            "simulate_failure": True,
        },
    )
    assert fallback_res.status_code == 200
    fb = fallback_res.json()
    assert fb["source"] == "fallback"
    assert fb["model"] == "deterministic"
    assert "Learn FastAPI" in fb["reply"]
    assert "Simulated LLM failure" in fb["fallback_reason"]
    assert "unavailable" not in fb["reply"].lower()


def test_career_chat_includes_web_search_context(client: TestClient) -> None:
    captured_payloads: list[dict] = []

    def chat_handler(request: httpx.Request) -> httpx.Response:
        captured_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Consider TypeScript and Next.js next."}}]},
        )

    def search_handler(_request: httpx.Request) -> httpx.Response:
        html_body = (
            '<a class="result__a" href="https://example.com/guide">React to Fullstack Guide</a>'
            '<a class="result__snippet">Learn Node.js, TypeScript, and Python APIs.</a>'
        )
        return httpx.Response(200, text=html_body)

    settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
    llm = LLMClient(settings, http_client=httpx.Client(transport=httpx.MockTransport(chat_handler)))
    search = WebSearchClient(
        enabled=True,
        http_client=httpx.Client(transport=httpx.MockTransport(search_handler)),
    )
    client.app.state.agent = AgentService(llm, web_search=search)

    profile_id, headers = _register(client, "search-chat@example.com")
    _create_goal_and_gap(client, profile_id, headers)

    res = client.post(
        "/api/agent/chat",
        headers=headers,
        json={"messages": [{"role": "user", "content": "What skills should I learn next?"}]},
    )
    assert res.status_code == 200
    assert res.json()["source"] == "ai"
    system_prompt = captured_payloads[0]["messages"][0]["content"]
    assert "React to Fullstack Guide" in system_prompt
    assert "Learn Node.js, TypeScript, and Python APIs." in system_prompt


def test_upskill_path_tailors_level_progression(client: TestClient) -> None:
    profile_id, headers = _register(client, "react-upskill@example.com")
    goal = client.post(
        f"/api/profiles/{profile_id}/goals",
        headers=headers,
        json={
            "title": "Upskill React.js to expert",
            "kind": "stack",
            "skills": [{"skill_id": 9, "required_proficiency": "expert"}],
            "starting_skills": [
                {"skill_id": 7, "proficiency": "advanced"},
                {"skill_id": 9, "proficiency": "beginner"},
            ],
        },
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    gap = client.post(f"/api/goals/{goal_id}/gap-analysis", headers=headers)
    assert gap.status_code == 201
    assert [item["name"] for item in gap.json()["refresh"]] == ["React.js"]

    path_res = client.post(
        f"/api/goals/{goal_id}/learning-paths?simulate_failure=true",
        headers=headers,
    )
    assert path_res.status_code == 201
    step = path_res.json()["steps"][0]
    assert step["title"] == "React.js"
    assert step["estimated_minutes"] == 210
    assert "beginner" in step["objectives"][0].lower()
    assert "expert" in step["objectives"][0].lower()
    assert "refactor" in step["exercise"].lower()
