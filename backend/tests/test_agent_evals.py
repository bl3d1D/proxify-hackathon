"""Behavioral evaluations for the career coach agent.

These evals guard against robotic echoes, leaked backend details, unnecessary
web searches on greetings, and low-quality LLM outputs.
"""

import httpx

from app.core.config import Settings
from app.services.agent_service import AgentService, LLMClient, WebSearchClient

SAMPLE_CONTEXT = {
    "display_name": "Alex",
    "weekly_hours": 6.0,
    "current_route": "/path",
    "current_skills": [
        {"name": "React", "proficiency": "advanced", "years_experience": 5.0},
        {"name": "Angular", "proficiency": "advanced", "years_experience": 4.0},
    ],
    "goals": [
        {
            "id": 1,
            "title": "Learn Python",
            "kind": "stack",
            "description": "Transition to backend APIs",
            "starting_skills": [{"name": "React", "proficiency": "advanced"}],
            "target_skills": [{"name": "Python", "required_proficiency": "intermediate"}],
            "learning_path": {
                "version": 1,
                "weekly_hours": 6.0,
                "total_estimated_minutes": 90,
                "ai_status": "ready",
                "steps": [
                    {
                        "position": 1,
                        "title": "Python",
                        "status": "not_started",
                        "transfer": "unrelated",
                        "estimated_minutes": 90,
                        "scheduled_start": "2026-12-11",
                        "lessons_learned": 0,
                        "lessons_total": 10,
                    }
                ],
            },
        }
    ],
}

FORBIDDEN_SNIPPETS = (
    'regarding "hi"',
    "unavailable",
    "fallback",
    "ollama",
    "backend/.env",
    "llm_api_key",
)


def _offline_agent() -> AgentService:
    def fail_llm(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
    llm = LLMClient(settings, http_client=httpx.Client(transport=httpx.MockTransport(fail_llm)))
    search = WebSearchClient(enabled=False)
    return AgentService(llm, web_search=search)


def test_eval_greetings_are_natural_and_never_echo() -> None:
    agent = _offline_agent()
    for greeting in ("hi", "HI", "Hello!", "hey there" if False else "hey"):
        result = agent.career_chat(
            user_context=SAMPLE_CONTEXT,
            messages=[{"role": "user", "content": greeting}],
        )
        lowered = result.answer.casefold()
        assert "Alex" in result.answer
        assert "Learn Python" in result.answer
        assert len(result.answer) < 320
        for bad in FORBIDDEN_SNIPPETS:
            assert bad not in lowered, f"Forbidden snippet {bad!r} in reply: {result.answer}"


def test_eval_acknowledgements_are_concise() -> None:
    agent = _offline_agent()
    for ack in ("thanks", "Thank you!", "ok"):
        result = agent.career_chat(
            user_context=SAMPLE_CONTEXT,
            messages=[{"role": "user", "content": ack}],
        )
        lowered = result.answer.casefold()
        assert "Python" in result.answer
        assert "regarding" not in lowered
        for bad in FORBIDDEN_SNIPPETS:
            assert bad not in lowered


def test_eval_pacing_question_uses_weekly_hours() -> None:
    agent = _offline_agent()
    result = agent.career_chat(
        user_context=SAMPLE_CONTEXT,
        messages=[{"role": "user", "content": "Is my weekly study pace realistic?"}],
    )
    assert "6.0h/week" in result.answer
    assert "Learn Python" in result.answer
    for bad in FORBIDDEN_SNIPPETS:
        assert bad not in result.answer.casefold()


def test_eval_greetings_skip_web_search() -> None:
    search_calls: list[str] = []

    def search_handler(request: httpx.Request) -> httpx.Response:
        search_calls.append(str(request.url))
        return httpx.Response(200, text="")

    def llm_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Hi Alex! How can I help with Python?"}}]},
        )

    settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
    llm = LLMClient(settings, http_client=httpx.Client(transport=httpx.MockTransport(llm_handler)))
    search = WebSearchClient(
        enabled=True,
        http_client=httpx.Client(transport=httpx.MockTransport(search_handler)),
    )
    agent = AgentService(llm, web_search=search)

    res = agent.career_chat(
        user_context=SAMPLE_CONTEXT,
        messages=[{"role": "user", "content": "HI"}],
    )
    assert res.source == "ai"
    assert search_calls == []


def test_eval_guard_rejects_bad_llm_outputs() -> None:
    bad_outputs = [
        "ok",
        '{"reply": "raw json"}',
        "Start Ollama locally or set LLM_API_KEY in backend/.env.",
        "The live AI model is unavailable right now.",
    ]
    for bad_text in bad_outputs:
        def handler(_request: httpx.Request, text: str = bad_text) -> httpx.Response:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": text}}]},
            )

        settings = Settings(llm_enabled=True, llm_api_key="", llm_model="qwen2.5:7b")
        llm = LLMClient(settings, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
        agent = AgentService(llm, web_search=WebSearchClient(enabled=False))

        res = agent.career_chat(
            user_context=SAMPLE_CONTEXT,
            messages=[{"role": "user", "content": "What skills should I learn next?"}],
        )
        assert res.source == "fallback"
        assert "Eval rejected reply" in res.fallback_reason
        for bad in FORBIDDEN_SNIPPETS:
            assert bad not in res.answer.casefold()
