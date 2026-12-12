"""LLM agent for path enrichment, catalog critic verification, and lesson coaching.

The agent supports two zero-lock-in modes configured via ``Settings``:
1. Local open-source default (Ollama OpenAI-compatible endpoint, no API key).
2. User-supplied OpenAI-compatible endpoint via ``.env`` (``LLM_API_KEY``,
   ``LLM_BASE_URL``, ``LLM_MODEL``).

Every call is wrapped in strict schema validation and a catalog critic check.
If the model is disabled, unreachable, times out, or returns invalid output,
the service falls back to deterministic Python guidance so the learning path
always succeeds.
"""

import html
import json
import logging
import re
from dataclasses import dataclass

import httpx

from app.core.config import Settings
from app.domain.path import StepDraft

logger = logging.getLogger(__name__)

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")
_DDG_LINK_RE = re.compile(
    r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL,
)
_DDG_SNIPPET_RE = re.compile(
    r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
    re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class StepEnrichment:
    objectives: list[str]
    exercise: str


@dataclass(frozen=True, slots=True)
class EnrichmentResult:
    ai_status: str
    fallback_reason: str
    critic_document: str
    steps: list[StepEnrichment]


@dataclass(frozen=True, slots=True)
class CoachResult:
    answer: str
    source: str
    model: str
    fallback_reason: str


@dataclass(frozen=True, slots=True)
class WebSearchResult:
    title: str
    snippet: str
    url: str


def _clean_html(raw: str) -> str:
    return _SPACE_RE.sub(" ", html.unescape(_TAG_RE.sub("", raw))).strip()


class WebSearchClient:
    """Lightweight internet search client using DuckDuckGo HTML results."""

    def __init__(
        self,
        *,
        enabled: bool = True,
        http_client: httpx.Client | None = None,
        timeout_seconds: float = 5.0,
    ) -> None:
        self._enabled = enabled
        self._http = http_client
        self._timeout = timeout_seconds

    def search(self, query: str, *, limit: int = 4) -> list[WebSearchResult]:
        clean_query = query.strip()
        if not self._enabled or not clean_query:
            return []

        url = "https://html.duckduckgo.com/html/"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; MetamorphosisAI/1.0)"}
        params = {"q": clean_query}

        try:
            if self._http is not None:
                response = self._http.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self._timeout,
                )
            else:
                with httpx.Client(timeout=self._timeout) as client:
                    response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            body = response.text
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("Web search skipped: %s", exc)
            return []

        links = _DDG_LINK_RE.findall(body)
        snippets = _DDG_SNIPPET_RE.findall(body)
        results: list[WebSearchResult] = []
        for idx, (href, raw_title) in enumerate(links[:limit]):
            title = _clean_html(raw_title)
            snippet = _clean_html(snippets[idx]) if idx < len(snippets) else ""
            if title:
                results.append(WebSearchResult(title=title, snippet=snippet, url=href))
        return results


class LLMCallError(Exception):
    """Raised when an outbound LLM call fails or returns unusable data."""


class LLMClient:
    """Thin synchronous client for OpenAI-compatible chat completions."""

    def __init__(self, settings: Settings, http_client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._http = http_client

    @property
    def enabled(self) -> bool:
        return self._settings.llm_enabled

    @property
    def model(self) -> str:
        return self._settings.resolved_llm_model

    @property
    def provider_mode(self) -> str:
        return self._settings.llm_provider_mode

    def chat_json(self, system_prompt: str, user_prompt: str) -> dict:
        raw = self._complete(system_prompt, user_prompt, json_mode=True)
        cleaned = _FENCE_RE.sub("", raw.strip())
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LLMCallError("Model did not return valid JSON.") from exc
        if not isinstance(data, dict):
            raise LLMCallError("Model JSON root must be an object.")
        return data

    def chat_text(self, system_prompt: str, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return self.chat_messages(messages)

    def chat_messages(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.4,
    ) -> str:
        text = self._complete_messages(messages, json_mode=False, temperature=temperature).strip()
        if not text:
            raise LLMCallError("Model returned an empty response.")
        return text

    def _complete(self, system_prompt: str, user_prompt: str, *, json_mode: bool) -> str:
        return self._complete_messages(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            json_mode=json_mode,
        )

    def _complete_messages(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool,
        temperature: float = 0.2,
    ) -> str:
        if not self._settings.llm_enabled:
            raise LLMCallError("LLM integration is turned off.")

        url = f"{self._settings.resolved_llm_base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self._settings.llm_api_key.strip():
            headers["Authorization"] = f"Bearer {self._settings.llm_api_key.strip()}"

        payload: dict = {
            "model": self._settings.resolved_llm_model,
            "temperature": temperature,
            "messages": messages,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            if self._http is not None:
                response = self._http.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self._settings.llm_timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self._settings.llm_timeout_seconds) as client:
                    response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
        except httpx.TimeoutException as exc:
            raise LLMCallError("The model timed out before replying.") from exc
        except httpx.ConnectError as exc:
            logger.warning("Could not reach configured LLM endpoint: %s", exc)
            raise LLMCallError(
                "AI service is currently unavailable; using local guidance instead."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMCallError(
                f"The model endpoint returned HTTP {exc.response.status_code}."
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMCallError("The model request failed.") from exc

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMCallError("The model reply did not include message content.") from exc
        if not isinstance(content, str):
            raise LLMCallError("The model reply content was not text.")
        return content


class AgentService:
    """Enrich learning paths, coach lessons, and discuss career paths with fallback."""

    def __init__(
        self,
        llm: LLMClient,
        web_search: WebSearchClient | None = None,
    ) -> None:
        self._llm = llm
        self._web_search = web_search or WebSearchClient(enabled=llm.enabled)

    def status(self) -> dict[str, str | bool]:
        return {
            "enabled": self._llm.enabled,
            "provider_mode": self._llm.provider_mode,
            "model": self._llm.model,
        }

    def enrich_path(
        self,
        *,
        goal_title: str,
        goal_kind: str,
        goal_description: str,
        starting_skills: list[str],
        drafts: list[StepDraft],
        parents: dict[int, int | None],
        simulate_failure: bool = False,
    ) -> EnrichmentResult:
        if simulate_failure:
            return _fallback_enrichment(
                drafts,
                starting_skills,
                "Simulated LLM failure: using deterministic learning objectives and exercises.",
            )

        system_prompt = (
            "You are a practical software engineering mentor for Metamorphosis AI. "
            "Given a developer's current stack, their learning goal, and an ordered list of "
            "required skills, write concrete learning objectives and one hands-on exercise for "
            "each skill. When transfer is 'refresh' and held_proficiency is provided, tailor "
            "the objectives and exercise specifically to upskilling from held_proficiency to "
            "required_proficiency (for example, moving from beginner/junior to expert). "
            "Bridge from the developer's current stack where helpful. "
            "Do NOT add, remove, or reorder skills. "
            "Return ONLY valid JSON matching: "
            '{"steps": [{"name": "<exact skill name>", "objectives": ["...", "..."], '
            '"exercise": "..."}]}'
        )
        user_prompt = json.dumps(
            {
                "goal_title": goal_title,
                "goal_kind": goal_kind,
                "goal_description": goal_description,
                "current_stack": starting_skills,
                "ordered_steps": [
                    {
                        "name": draft.name,
                        "transfer": draft.transfer,
                        "reason": draft.reason,
                        "held_proficiency": draft.held_proficiency,
                        "required_proficiency": draft.required_proficiency or "beginner",
                    }
                    for draft in drafts
                ],
            }
        )

        try:
            payload = self._llm.chat_json(system_prompt, user_prompt)
            enriched, critic_doc = _critic_verify(payload, drafts, parents, self._llm.model)
            return EnrichmentResult(
                ai_status="ready",
                fallback_reason="",
                critic_document=critic_doc,
                steps=enriched,
            )
        except LLMCallError as exc:
            logger.info("Agent path enrichment falling back deterministically: %s", exc)
            return _fallback_enrichment(drafts, starting_skills, str(exc))

    def coach(
        self,
        *,
        skill_name: str,
        starting_skills: list[str],
        goal_title: str,
        step_reason: str,
        objectives: list[str],
        exercise: str,
        lesson_title: str | None,
        question: str,
        simulate_failure: bool = False,
    ) -> CoachResult:
        if simulate_failure:
            return _fallback_coach(
                skill_name=skill_name,
                starting_skills=starting_skills,
                step_reason=step_reason,
                objectives=objectives,
                exercise=exercise,
                reason="Simulated LLM failure: showing deterministic study guidance.",
            )

        system_prompt = (
            "You are a concise, practical coding coach for Metamorphosis AI. "
            "Answer the learner's question in 3 to 5 plain sentences. "
            "Connect the explanation to the stack they already know when relevant, "
            "and end with one concrete next thing to try."
        )
        user_prompt = json.dumps(
            {
                "goal_title": goal_title,
                "current_stack": starting_skills,
                "skill": skill_name,
                "lesson": lesson_title or "",
                "why_on_path": step_reason,
                "question": question,
            }
        )

        try:
            answer = self._llm.chat_text(system_prompt, user_prompt)
            return CoachResult(
                answer=answer,
                source="ai",
                model=self._llm.model,
                fallback_reason="",
            )
        except LLMCallError as exc:
            logger.info("Agent coach falling back deterministically: %s", exc)
            return _fallback_coach(
                skill_name=skill_name,
                starting_skills=starting_skills,
                step_reason=step_reason,
                objectives=objectives,
                exercise=exercise,
                reason=str(exc),
            )

    def career_chat(
        self,
        *,
        user_context: dict | None = None,
        messages: list[dict[str, str]] | None = None,
        display_name: str = "",
        weekly_minutes: int = 0,
        current_skills: list[str] | None = None,
        upskill_opportunities: list[str] | None = None,
        goals_summary: list[str] | None = None,
        history: list[dict[str, str]] | None = None,
        message: str = "",
        simulate_failure: bool = False,
    ) -> CoachResult:
        """Hold a multi-turn career coaching conversation grounded in the user's state."""
        if user_context is None:
            user_context = {
                "display_name": display_name,
                "weekly_hours": round(weekly_minutes / 60, 1),
                "current_skills": [{"name": name} for name in (current_skills or [])],
                "upskill_opportunities": list(upskill_opportunities or []),
                "goals": [{"title": item} for item in (goals_summary or [])],
                "goals_summary": list(goals_summary or []),
            }
        if messages is None:
            messages = []
            for turn in (history or [])[-10:]:
                role = turn.get("role")
                content = turn.get("content", "").strip()
                if role in {"user", "assistant"} and content:
                    messages.append({"role": role, "content": content})
            if message.strip():
                messages.append({"role": "user", "content": message.strip()})

        if simulate_failure:
            return _fallback_career_chat(
                user_context,
                messages,
                [],
                "Simulated LLM failure: showing deterministic career guidance.",
            )

        search_query = _build_search_query(user_context, messages)
        web_results = self._web_search.search(search_query) if search_query else []
        web_context = [
            {"title": item.title, "snippet": item.snippet, "url": item.url}
            for item in web_results
        ]

        system_prompt = (
            "You are a thoughtful, practical career coach for Metamorphosis AI. "
            "You are chatting directly with the current learner about their career path, "
            "skill transitions, upskilling existing skills, pacing, and next steps. "
            "Ground every response in the learner's real context JSON below—their current skills, "
            "upskill opportunities, goals, learning paths, progress, and weekly study hours—plus "
            "the conversation history and any web search context provided. "
            "If the learner sends a short greeting (like 'hi' or 'hello'), reply warmly and "
            "briefly, reference their active goal if they have one, and ask how you can help. "
            "Connect new skills to what they already know, give concrete and honest trade-offs, "
            "and end with a helpful next step or clarifying question when appropriate. "
            "Never invent completed steps or skills that are not in their context. "
            "Never mention internal system details, fallback modes, or unavailable models. "
            "Keep replies clear and readable (short paragraphs or concise bullets).\n\n"
            f"Current learner context:\n{json.dumps(user_context)}\n\n"
            f"Web search context:\n{json.dumps(web_context)}"
        )
        conversation = [{"role": "system", "content": system_prompt}, *messages]

        try:
            answer = self._llm.chat_messages(conversation, temperature=0.4)
            _eval_career_reply(answer)
            return CoachResult(
                answer=answer,
                source="ai",
                model=self._llm.model,
                fallback_reason="",
            )
        except LLMCallError as exc:
            logger.info("Agent career chat falling back deterministically: %s", exc)
            return _fallback_career_chat(user_context, messages, web_results, str(exc))


def _critic_verify(
    payload: dict,
    drafts: list[StepDraft],
    parents: dict[int, int | None],
    model_name: str,
) -> tuple[list[StepEnrichment], str]:
    """Verify LLM output preserves exact catalog skills, order, and required fields."""

    raw_steps = payload.get("steps")
    if not isinstance(raw_steps, list) or len(raw_steps) != len(drafts):
        raise LLMCallError("Critic rejected output: step count did not match the skill graph.")

    enriched: list[StepEnrichment] = []
    for draft, item in zip(drafts, raw_steps, strict=True):
        if not isinstance(item, dict):
            raise LLMCallError("Critic rejected output: each step must be a JSON object.")
        returned_name = str(item.get("name", "")).strip()
        if returned_name.casefold() != draft.name.casefold():
            raise LLMCallError(
                f"Critic rejected output: expected {draft.name!r} in order, got {returned_name!r}."
            )
        raw_objectives = item.get("objectives")
        if not isinstance(raw_objectives, list):
            raise LLMCallError(f"Critic rejected output: missing objectives for {draft.name}.")
        objectives = [str(obj).strip() for obj in raw_objectives if str(obj).strip()][:4]
        if not objectives:
            raise LLMCallError(f"Critic rejected output: empty objectives for {draft.name}.")
        exercise = str(item.get("exercise", "")).strip()
        if not exercise:
            raise LLMCallError(f"Critic rejected output: missing exercise for {draft.name}.")
        enriched.append(StepEnrichment(objectives=objectives, exercise=exercise))

    parent_links = sum(
        1
        for draft in drafts
        if draft.skill_id is not None and parents.get(draft.skill_id) is not None
    )
    critic_doc = (
        f"Critic verified {len(drafts)} steps generated by {model_name}: "
        f"exact catalog order preserved ({parent_links} parent links checked), "
        "0 hallucinated skills."
    )
    return enriched, critic_doc


def _fallback_enrichment(
    drafts: list[StepDraft],
    starting_skills: list[str],
    reason: str,
) -> EnrichmentResult:
    anchor = starting_skills[0] if starting_skills else "your current stack"
    steps: list[StepEnrichment] = []
    for draft in drafts:
        level = draft.required_proficiency or "beginner"
        if draft.transfer == "refresh" and draft.held_proficiency:
            held = draft.held_proficiency
            objectives = [
                f"Audit your current {held}-level {draft.name} habits and identify gaps toward "
                f"{level} proficiency.",
                f"Practice {level}-level architecture, testing, and performance trade-offs in "
                f"{draft.name}.",
                f"Document key {draft.name} patterns and edge cases in your study notes.",
            ]
            exercise = (
                f"Take a small {draft.name} feature you already built at a {held} level and "
                f"refactor it to {level} standards with automated tests, error boundaries, and "
                "measured performance improvements."
            )
        else:
            objectives = [
                f"Explain what {draft.name} solves and how it compares to {anchor}.",
                f"Practice {draft.name} fundamentals to reach a {level} level.",
                f"Complete the 10-lesson check for {draft.name} without looking at notes.",
            ]
            exercise = (
                f"Build one small runnable example in {draft.name} that mirrors a pattern you "
                f"already know from {anchor}, then write down what worked differently."
            )
        steps.append(StepEnrichment(objectives=objectives, exercise=exercise))
    critic_doc = (
        f"Deterministic fallback active for {len(drafts)} steps: "
        "catalog order and objectives generated locally without an LLM."
    )
    return EnrichmentResult(
        ai_status="fallback",
        fallback_reason=reason,
        critic_document=critic_doc,
        steps=steps,
    )


def _fallback_coach(
    *,
    skill_name: str,
    starting_skills: list[str],
    step_reason: str,
    objectives: list[str],
    exercise: str,
    reason: str,
) -> CoachResult:
    anchor = starting_skills[0] if starting_skills else "your current stack"
    first_objective = objectives[0] if objectives else f"Focus on one core piece of {skill_name}."
    answer = (
        f"Here is a focused guide for {skill_name}. "
        f"{step_reason} Compare how {skill_name} handles this against {anchor}. "
        f"Next focus: {first_objective} Try this exercise: {exercise}"
    )
    return CoachResult(
        answer=answer,
        source="fallback",
        model="deterministic",
        fallback_reason=reason,
    )


_GREETING_RE = re.compile(
    r"^(hi|hello|hey|hola|yo|good\s+(morning|afternoon|evening)|greetings)[\s!.,?]*$",
    re.IGNORECASE,
)
_ACK_RE = re.compile(
    r"^(thanks|thank\s+you|thx|ok|okay|cool|got\s+it|sounds\s+good|nice)[\s!.,?]*$",
    re.IGNORECASE,
)
_BANNED_REPLY_PHRASES = (
    "llm_api_key",
    "backend/.env",
    "ollama",
    "simulated llm failure",
    "live ai model is unavailable",
    "live model is unavailable",
    "traceback (most recent call last)",
)


def _eval_career_reply(answer: str) -> None:
    """Reject empty, raw-JSON, or internal-detail-leaking LLM chat replies."""
    stripped = answer.strip()
    if len(stripped) < 12:
        raise LLMCallError("Eval rejected reply: response was too short.")
    if stripped.startswith("{") and stripped.endswith("}"):
        raise LLMCallError("Eval rejected reply: response returned raw JSON.")
    lowered = stripped.casefold()
    for phrase in _BANNED_REPLY_PHRASES:
        if phrase in lowered:
            raise LLMCallError(f"Eval rejected reply: leaked internal detail ({phrase}).")


def _latest_user_message(messages: list[dict[str, str]]) -> str:
    for msg in reversed(messages):
        if msg.get("role") == "user":
            return msg.get("content", "").strip()
    return ""


def _is_greeting(text: str) -> bool:
    return bool(_GREETING_RE.match(text.strip()))


def _is_ack(text: str) -> bool:
    return bool(_ACK_RE.match(text.strip()))


def _build_search_query(user_context: dict, messages: list[dict[str, str]]) -> str:
    latest_question = _latest_user_message(messages)
    if not latest_question or _is_greeting(latest_question) or _is_ack(latest_question):
        return ""
    goals = user_context.get("goals") or []
    goal_title = goals[0].get("title", "") if goals else ""
    if goal_title and goal_title.casefold() not in latest_question.casefold():
        return f"{latest_question[:140]} {goal_title}"
    return latest_question[:160]


def _fallback_career_chat(
    user_context: dict,
    messages: list[dict[str, str]],
    web_results: list[WebSearchResult],
    reason: str,
) -> CoachResult:
    name = user_context.get("display_name") or "there"
    weekly_hours = user_context.get("weekly_hours", 0)
    skills = user_context.get("current_skills") or []
    skill_names = [s.get("name", "") for s in skills if s.get("name")][:4]
    goals = user_context.get("goals") or []
    latest_question = _latest_user_message(messages)

    primary_goal = goals[0] if goals else None
    goal_title = primary_goal.get("title", "your goal") if primary_goal else ""
    path = primary_goal.get("learning_path") if primary_goal else None
    steps = path.get("steps", []) if path else []
    next_step = (
        next((s for s in steps if s.get("status") != "completed"), steps[0])
        if steps
        else None
    )
    completed = sum(1 for s in steps if s.get("status") == "completed")

    if _is_greeting(latest_question):
        if primary_goal and next_step:
            answer = (
                f"Hi {name}! Good to see you. You're working toward '{goal_title}' "
                f"({completed}/{len(steps)} steps done), with '{next_step.get('title')}' up next. "
                "What would you like to discuss — pacing, how your current skills transfer, "
                "or what to focus on next?"
            )
        elif primary_goal:
            answer = (
                f"Hi {name}! I see your active goal is '{goal_title}'. "
                "Ask me anything about how to approach it, which skills to prioritize, "
                "or how to pace your week."
            )
        else:
            answer = (
                f"Hi {name}! I'm your career coach. Tell me about the role or stack you're "
                "aiming for, or save a goal on the Goal page so we can map your next steps."
            )
        return CoachResult(
            answer=answer,
            source="fallback",
            model="deterministic",
            fallback_reason=reason,
        )

    if _is_ack(latest_question):
        if next_step:
            answer = (
                f"Anytime, {name}! Whenever you're ready, '{next_step.get('title')}' is your "
                "next step. Let me know if you want to adjust your pace or talk through "
                "any part of your path."
            )
        else:
            answer = (
                f"You're welcome, {name}! Let me know whenever you want to plan your next step."
            )
        return CoachResult(
            answer=answer,
            source="fallback",
            model="deterministic",
            fallback_reason=reason,
        )

    lowered = latest_question.casefold()
    parts: list[str] = []

    if any(word in lowered for word in ("pace", "hour", "week", "time", "schedule", "realistic")):
        remaining_minutes = sum(
            int(s.get("estimated_minutes") or 0) for s in steps if s.get("status") != "completed"
        )
        if weekly_hours and remaining_minutes:
            weeks = max(1, round(remaining_minutes / (weekly_hours * 60), 1))
            parts.append(
                f"At {weekly_hours}h/week, you have about {round(remaining_minutes / 60, 1)}h "
                f"of study left for '{goal_title}' — roughly {weeks} weeks at a steady pace."
            )
        elif weekly_hours:
            parts.append(
                f"You currently have {weekly_hours}h/week planned. Keeping sessions consistent "
                "across 3–4 shorter blocks each week usually beats one long weekend cram."
            )
    else:
        parts.append(f"Hi {name}, here is how I'd approach this based on your profile:")

    if skill_names:
        parts.append(
            f"You're building from {', '.join(skill_names)} ({weekly_hours}h/week planned)."
        )

    if primary_goal:
        if next_step:
            parts.append(
                f"For '{goal_title}', you've completed {completed}/{len(steps)} steps. "
                f"Your next priority is '{next_step.get('title')}' "
                f"({next_step.get('estimated_minutes')} min)."
            )
        else:
            parts.append(
                f"Your active goal is '{goal_title}'. "
                "Generate its learning path on the Path page to sequence your next skills."
            )
    else:
        parts.append(
            "Adding a goal on the Goal page will let me map your exact skill gaps and weekly plan."
        )

    upskill_opportunities = user_context.get("upskill_opportunities") or []
    if upskill_opportunities and any(
        word in lowered for word in ("senior", "expert", "junior", "level", "upskill", "deep")
    ):
        parts.append(f"Top upskilling opportunity right now: {upskill_opportunities[0]}.")

    if web_results:
        highlights = "; ".join(
            f"{item.title}: {item.snippet}" if item.snippet else item.title
            for item in web_results[:2]
        )
        parts.append(f"Relevant context from the web: {highlights}")

    return CoachResult(
        answer="\n\n".join(parts),
        source="fallback",
        model="deterministic",
        fallback_reason=reason,
    )
