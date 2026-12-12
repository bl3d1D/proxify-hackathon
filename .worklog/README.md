# Work log

Key decisions that shaped Metamorphosis AI, linked to commits with `Decision: D#` trailers.

## About your build

| | |
|---|---|
| Stack you built in | Python |
| Interface (API, CLI, UI, other) | API and Angular UI |
| Coding agent(s) and model(s) | Cursor Grok 4.7, Antigravity |
| LLM used in the agent feature | Local Ollama default (`qwen2.5:7b`) or any `.env` OpenAI-compatible model, with silent deterministic fallback |
| Extensions built, if any | Floating persisted Career Coach with web search & evals, Study Notes merged into Path + in-lesson notes, Profile Strength Radar chart, role-title skill derivation, live path step mutations, CI workflow |

## Decisions

### D1. Submit Python, and keep Angular as a client
- **When:** day 1, architecture | **Commits:** `a2a2181`
- **Choice:** FastAPI owns data, skill matching, scheduling, radar scoring, and agent rules; Angular is a thin UI client.
- **Why:** The assigned stack is Python; domain rules must stay in Python.

### D2. Use synchronous SQLAlchemy sessions
- **When:** day 1, architecture | **Commits:** `a2a2181`
- **Choice:** Sync SQLAlchemy sessions, plain `def` FastAPI routes, and Alembic migrations.
- **Why:** SQLite is local; sync routes avoid blocking an async event loop and keep pytest idiomatic.

### D3. Treat the copied skill file as a closed tree and nothing more
- **When:** day 1, data | **Commits:** `a2a2181`
- **Choice:** Copy `skills.json` unchanged, validate parent links and acyclicity at startup, and seed SQLite.
- **Why:** Inventing edges would contradict the official catalog; startup checks prevent silent corruption.

### D4. Save the profile on an account with JWT login
- **When:** day 1, data | **Commits:** `eebd283`
- **Choice:** Email + hashed password accounts issuing JWTs; all profile/goal/path/note/chat routes enforce ownership.
- **Why:** Replaces the initial browser-only token so returning users can sign in from any browser with strict isolation.

### D5. Split the Angular client into services, components, and pages
- **When:** day 1, architecture | **Commits:** `ed2fe03`
- **Choice:** Separate HTTP calls (`services/`), reusable controls (`components/`), and route views (`pages/`).
- **Why:** Keeps API calls out of templates and gives new features a clean landing structure.

### D6. Put the signed-in app in a persistent sidebar with scrolling main pane
- **When:** day 1, interface | **Commits:** `5415856`, `f790924`, `a2fb59c`
- **Choice:** Show logo + login before sign-in; after sign-in, anchor a full-height sidebar (collapsing to a top bar on phones) while only the main content scrolls.
- **Why:** Keeps navigation and logout accessible across desktop and mobile viewports.

### D7. Keep name, weekly hours, and sign-in controls in Settings
- **When:** day 1, interface | **Commits:** `8339114`
- **Choice:** Manage display name, weekly study hours, email, and password on Settings.
- **Why:** Keeps account management separate from learning workflows.

### D8. Classify the gap only from parent links
- **When:** day 1, data | **Commits:** `784469e`
- **Choice:** Derive skip, refresh, direct foundation, partial, related, unrelated, and prerequisite classes solely from `parent_id` and stored proficiencies.
- **Why:** Respects D3 (no invented edges) while giving accurate transfer guidance from the catalog tree.

### D9. Single search for catalog or custom skills
- **When:** day 1, interface | **Commits:** `0ed4065`
- **Choice:** Unified search input that matches catalog skills or creates a custom skill name.
- **Why:** Removes friction when entering skills not listed in `skills.json`.

### D10. Plain step language and compact controls
- **When:** day 1, interface | **Commits:** `de8a234`, `b87a1d4`, `850c137`, `dd4e3ed`
- **Choice:** Explain dependencies as plain actionable steps and keep buttons proportional to their labels.
- **Why:** Improves scannability and avoids raw graph jargon.

### D11. Lessons verify comprehension and advance goal progress
- **When:** day 1–2, data | **Commits:** `4166999`, `70b0a3d`
- **Choice:** Seed 10 progressive lessons per catalog skill in SQLite at startup (and persist custom-skill lessons on first access); passing all 10 quizzes completes the step.
- **Why:** Verifies comprehension instead of a manual checkbox and loads instantly.

### D12. LLM path enricher and catalog critic with open-source default and deterministic fallback
- **When:** day 3, agent | **Commits:** `e3fe19f`
- **Choice:** Add `AgentService` + `LLMClient` in Python using synchronous `httpx`, defaulting to local Ollama (`qwen2.5:7b`) or any `.env` OpenAI-compatible provider, verifying LLM output against `parent_id` order with zero hallucinated skills, and falling back deterministically on error.
- **Why:** Delivers agentic guidance with zero vendor lock-in and guaranteed offline reliability.

### D13. Fix custom-skill removal, local timezone, and add CI/Makefile workflows
- **When:** day 3, architecture | **Commits:** `d1e97ca`
- **Choice:** Add `DELETE /api/gap-analyses/{id}/custom-skills`, use local browser timezone for dates, and add `Makefile` + GitHub Actions CI enforcing tests, lint, build, and `< 200` worklog lines.
- **Why:** Closes UX bugs and ensures repeatable verification on every push.

### D14. Persist career chat and study notes per account, and compute skill-level upskilling in Python
- **When:** day 3, architecture | **Commits:** `4840fb0`, `812680a`, `039bc3b`
- **Choice:** Add SQLite tables (`career_messages`, `study_notes`) via migration `0009`, validated `http/https` note links, multi-turn `AgentService.career_chat`, and Python `upskill-check` with level-jump duration scaling.
- **Why:** Keeps career context, link safety, and proficiency-gap logic in Python while giving learners a persistent mentor and study library.

### D15. Add web search context and behavioral evals to Career Coach
- **When:** day 4, agent | **Commits:** `3af4911`, `c29031d`
- **Choice:** Add DuckDuckGo web search (`WebSearchClient`), greeting/acknowledgement handling, reply eval guard (`_eval_career_reply`), and `test_agent_evals.py`.
- **Why:** Grounds career replies in live web context while preventing robotic echoes and off-spec replies.

### D16. Keep fallback behavior and model internals invisible in the UI
- **When:** day 4, interface | **Commits:** `3af4911`, `c29031d`
- **Choice:** Remove model names, `Ollama`/`.env` hints, critic diagnostics, and fallback/test buttons from the UI while keeping deterministic fallback silent behind the scenes.
- **Why:** Keeps the interface focused on the learner rather than backend implementation details.

### D17. Independent profile skills, title-derived goals, and auto-created paths
- **When:** day 4, architecture | **Commits:** `df496eb`
- **Choice:** Manage profile skills as independent tags, derive catalog skills from role/goal titles (`role_skills.py`), auto-create learning paths on goal save, and auto-add completed course skills to `ProfileSkill`.
- **Why:** Eliminates repetitive skill re-entry and keeps profiles continuously updated as courses finish.

### D18. Technology-specific lessons, strict note links, and profile strength radar
- **When:** day 4, data | **Commits:** `df496eb`
- **Choice:** Upgrade `lessons.py` with concrete 10-lesson curricula (printing, data types, loops, pitfalls, testing), enforce strict domain validation on Note links, and add `GET /api/profiles/{id}/strength` rendered as a 6-domain SVG radar chart on Settings.
- **Why:** Makes courses genuinely educational and visualizes learner strengths across engineering areas.

### D19. Live path-change mutations, auto-rescheduling on Settings hours change, and Progress Up Next
- **When:** day 4, architecture | **Commits:** `01bc567`
- **Choice:** Add `POST /api/learning-paths/{id}/steps` and `DELETE /api/learning-paths/{id}/steps/{step_id}`, auto-prune active paths when removing gap stops, auto-reschedule remaining steps when weekly hours change in Settings, and display **Up next** + last change on `/progress`.
- **Why:** Makes path changes seamless while preserving all completed lessons and clearly demonstrating progress + adaptation on screen.
