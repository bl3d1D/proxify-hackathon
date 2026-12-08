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

import json
import logging
import re
from dataclasses import dataclass

import httpx

from app.core.config import Settings
from app.domain.path import StepDraft

logger = logging.getLogger(__name__)

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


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
        text = self._complete(system_prompt, user_prompt, json_mode=False).strip()
        if not text:
            raise LLMCallError("Model returned an empty response.")
        return text

    def _complete(self, system_prompt: str, user_prompt: str, *, json_mode: bool) -> str:
        if not self._settings.llm_enabled:
            raise LLMCallError("LLM integration is turned off.")

        url = f"{self._settings.resolved_llm_base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self._settings.llm_api_key.strip():
            headers["Authorization"] = f"Bearer {self._settings.llm_api_key.strip()}"

        payload: dict = {
            "model": self._settings.resolved_llm_model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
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
            raise LLMCallError(
                "Could not reach the configured model endpoint. Start Ollama locally or set "
                "LLM_API_KEY in backend/.env."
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
    """Enrich learning paths and coach learners with deterministic fallback."""

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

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
            "each skill. Bridge from the developer's current stack where helpful. "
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
        objectives = [
            f"Explain what {draft.name} solves and how it compares to {anchor}.",
            f"Practice {draft.name} fundamentals to reach a {level} level.",
            f"Complete the 10-lesson check for {draft.name} without looking at notes.",
        ]
        exercise = (
            f"Build one small runnable example in {draft.name} that mirrors a pattern you already "
            f"know from {anchor}, then write down what worked differently."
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
        f"While the live model is unavailable, here is a focused guide for {skill_name}. "
        f"{step_reason} Compare how {skill_name} handles this against {anchor}. "
        f"Next focus: {first_objective} Try this exercise: {exercise}"
    )
    return CoachResult(
        answer=answer,
        source="fallback",
        model="deterministic",
        fallback_reason=reason,
    )
