# Work log

Key decisions that shaped Metamorphosis AI, linked to commits with `Decision: D#` trailers.

## About your build

| | |
|---|---|
| Stack you built in | Python |
| Interface (API, CLI, UI, other) | API and Angular UI |
| Coding agent(s) and model(s) | Cursor Grok 4.7, Antigravity |
| LLM used in the agent feature | Open-source local Ollama default (`qwen2.5:7b`) or any `.env` OpenAI-compatible model, with deterministic Python fallback |
| Extensions built, if any | Lesson coach, critic verification, custom-skill removal, CI workflow |

## Decisions

### D1. Submit Python, and keep Angular as a client
- **When:** day 1, architecture | **Commits:** `a2a2181`
- **Choice:** FastAPI owns data, skill matching, scheduling, and agent rules; Angular is a thin UI client.
- **Why:** The assigned stack is Python (home stack is JS/React); domain rules must stay in Python.

### D2. Use synchronous SQLAlchemy sessions
- **When:** day 1, architecture | **Commits:** `a2a2181`
- **Choice:** Sync SQLAlchemy sessions, plain `def` FastAPI routes, and Alembic migrations.
- **Why:** SQLite is local; sync routes avoid blocking an async event loop and keep pytest idiomatic.

### D3. Treat the copied skill file as a closed tree and nothing more
- **When:** day 1, data | **Commits:** `a2a2181`
- **Choice:** Copy `skills.json` unchanged, validate parent links and acyclicity at startup, and seed SQLite.
- **Why:** Inventing edges would contradict the official catalog; startup checks prevent silent corruption.

### D4. Give each profile a secret the browser keeps
- **When:** day 1, data | **Commits:** `5f9f341`
- **Choice:** Return a random key once on profile creation and store only its hash.
- **Why:** Prevent browsing other profiles by ID. *(Replaced by D5 so users can sign in across browsers.)*

### D5. Save the profile on an account with JWT login
- **When:** day 1, data | **Commits:** `eebd283`
- **Choice:** Email + hashed password accounts issuing JWTs; all profile/goal/path routes check ownership.
- **Why:** Replaces D4 so returning users can sign in from any browser while preserving strict isolation.

### D6. Split the Angular client into services, components, and pages
- **When:** day 1, architecture | **Commits:** `ed2fe03`
- **Choice:** Separate HTTP calls (`services/`), reusable controls (`components/`), and route views (`pages/`).
- **Why:** Keeps API calls out of UI templates and gives new features a clean landing structure.

### D7. Put the signed-in app in a sidebar
- **When:** day 1, interface | **Commits:** `5415856`
- **Choice:** Show logo + login form before sign-in; after sign-in, navigate via a persistent sidebar with Settings on its own route.
- **Why:** Separates private account settings from learning workflows and scales cleanly as pages are added.

### D8. Scroll the page, not the sidebar
- **When:** day 1, interface | **Commits:** `f790924`
- **Choice:** Drop the side save card, lock the sidebar to full viewport height, and scroll only the main page.
- **Why:** Keeps navigation and logout anchored while long pages scroll; stacks cleanly on narrow viewports.

### D9. Keep the name and weekly hours in settings
- **When:** day 1, interface | **Commits:** `8339114`
- **Choice:** Store display name and weekly study hours on Settings; leave the skill list focused on skills.
- **Why:** Removes the redundant developer card from the skill view so each screen has one job.

### D10. Classify the gap only from parent links
- **When:** day 1, data | **Commits:** `784469e`
- **Choice:** Derive skip, refresh, direct foundation, partial, related, unrelated, and prerequisite classes solely from `parent_id` and stored proficiencies.
- **Why:** Respects D3 (no invented edges) while giving accurate transfer guidance from the catalog tree.

### D11. Start on the goal, in two steps
- **When:** day 1, interface | **Commits:** `4bc1dee`
- **Choice:** Land signed-in users on a two-step Goal wizard: current stack first, then target stack and extras, saved together.
- **Why:** Current skills are the starting point for every goal; combining them removes an unnecessary separate Profile page.

### D12. Require a current stack, and do not suggest this product's stack
- **When:** day 1, interface | **Commits:** `1569c31`
- **Choice:** Disable Next until at least one current skill is added; remove Angular/Python starter shortcuts.
- **Why:** Keeps suggestions neutral and ensures every gap analysis has a real baseline.

### D13. Close the steps and show the map
- **When:** day 1, interface | **Commits:** `931cf8a`
- **Choice:** Saving closes the wizard and displays the ordered skill map (prerequisites before targets) with an "Add new goal" action.
- **Why:** Gives immediate clarity on what to learn next without cluttering the screen with the form.

### D14. Cancel leaves the steps and returns to the map
- **When:** day 1, interface | **Commits:** `3e12bcd`
- **Choice:** Cancel drops draft edits and returns to saved goals; hidden when no goal exists yet.
- **Why:** Prevents losing sight of existing goals when backing out of a new draft.

### D15. Load the map before the stepper; empty skills on a new goal
- **When:** day 1, interface | **Commits:** `b0753a9`
- **Choice:** Wait for saved goals to load before rendering the stepper or map; start each new goal with an empty stack list.
- **Why:** Eliminates initial stepper flash and avoids leaking skills from an earlier goal into a new one.

### D16. Each goal keeps the stack it started from
- **When:** day 1, data | **Commits:** `0ed4065`
- **Choice:** Store `start` skills per goal and classify the gap against them so later goals never mutate earlier ones.
- **Why:** Allows learners to track multiple independent stack transitions side by side.

### D17. One search, and parents only on the saved goal
- **When:** day 1, interface | **Commits:** `0ed4065`
- **Choice:** Single unified search box that matches catalog skills or creates a custom skill name; parent links appear on the saved map.
- **Why:** Removes friction when entering skills not listed in `skills.json`.

### D18. Goals sit side by side, and the path speaks in steps
- **When:** day 1, interface | **Commits:** `de8a234`
- **Choice:** Display saved goals in a responsive layout and explain dependencies as actionable learning steps instead of raw graph jargon.
- **Why:** Improves scannability and turns catalog links into plain human guidance.

### D19. Smaller buttons, plain step headers
- **When:** day 1, interface | **Commits:** `b87a1d4`, `850c137`, `dd4e3ed`
- **Choice:** Tighten button padding and simplify step headers to plain active-underlined titles.
- **Why:** Reduces visual clutter and keeps controls proportional to their labels.

### D20. Drop APIs the goal screen does not call
- **When:** day 1, API | **Commits:** `3e70c83`
- **Choice:** Remove unused goal-edit and preset endpoints after each goal began owning its own starting stack.
- **Why:** Reduces dead surface area and keeps the backend focused on active workflows.

### D21. A path is a schedule of the latest gap
- **When:** day 1, data | **Commits:** `0ef7412`
- **Choice:** Pack included missing/refresh steps into weekly hour budgets; parent steps block children while siblings stay independent; rescheduling moves only remaining steps.
- **Why:** Turns gap analysis into a realistic, adaptable timeline that preserves completed work.

### D22. Lessons mark progress toward the goal
- **When:** day 1, interface | **Commits:** `4166999`
- **Choice:** Opening a step unlocks 10 progressive lessons with 2–3 quiz questions each; passing all 10 completes the step and advances goal percentage.
- **Why:** Verifies real comprehension instead of a single manual checkbox.

### D23. A top bar on a phone, a slimmer column below a laptop
- **When:** day 2, interface | **Commits:** `a2fb59c`
- **Choice:** Narrow the sidebar below laptop width and collapse it into a top bar with a menu toggle on phones.
- **Why:** Keeps navigation usable across mobile and tablet widths without crowding page content.

### D24. Store ten lessons for every catalog skill
- **When:** day 2, data | **Commits:** `70b0a3d`
- **Choice:** Seed all 10 lessons per catalog skill in SQLite at startup and persist custom-skill lessons on first access.
- **Why:** Ensures lessons load instantly and consistently across paths while keeping user progress in a separate table.

### D25. One teal SaaS palette
- **When:** day 2, interface | **Commits:** `726a55f`
- **Choice:** Standardize on one sans typeface, mint page background, white cards, teal actions with high-contrast dark text, and visible borders.
- **Why:** Delivers a cohesive, accessible interface across all routes.

### D26. A connected stepper on the goal
- **When:** day 2, interface | **Commits:** `a47d462`
- **Choice:** Render the two-step goal wizard as a connected circle track showing current, completed, and locked states.
- **Why:** Makes wizard progress immediately clear at a glance.

### D27. Add an LLM path enricher, catalog critic, and lesson coach with open-source default and deterministic fallback
- **When:** day 3, agent | **Commits:** `e3fe19f`
- **Choice:** Add `AgentService` + `LLMClient` in Python using synchronous `httpx`, defaulting to local Ollama (`qwen2.5:7b`) or any `.env` OpenAI-compatible provider, verifying every LLM response against the catalog (`parent_id` order, zero hallucinated skills), unlocking independent sibling steps (`canOpen`), and falling back deterministically (`ai_status="fallback"`) on any error or timeout with UI **Test fallback** and lesson coach controls.
- **Why:** Fulfills core agent capability with zero vendor lock-in while guaranteeing offline reliability and verifiable failure handling.

### D28. Fix custom-skill removal, local timezone, and add CI/Makefile workflows
- **When:** day 3, architecture | **Commits:** `d1e97ca`
- **Choice:** Add `DELETE /api/gap-analyses/{id}/custom-skills` and wire remove buttons for custom stops, replace hardcoded `Europe/Tirane` dates with local browser timezone, and add root `Makefile` + GitHub Actions CI enforcing tests, lint, build, and `< 200` worklog lines.
- **Why:** Closes real UX bugs and ensures repeatable verification on every push.

### D29. Persist career chat and study notes per account, and compute skill-level upskilling in Python
- **When:** day 3, architecture | **Commits:** `4840fb0`, `812680a`, `039bc3b`
- **Choice:** Add SQLite tables (`career_messages`, `study_notes`) via migration `0009` with account-scoped APIs, validated `http/https` note links, multi-turn `AgentService.career_chat` with deterministic fallback, and a Python `upskill-check` endpoint plus level-jump duration scaling for upskilling held skills (such as React beginner to expert).
- **Why:** Keeps all career-context assembly, link safety, and proficiency-gap logic in Python while giving learners a persistent career mentor, study library, and clear upskilling paths.

### D30. Add web search context and behavioral evals to Career Coach
- **When:** day 4, agent
- **Choice:** Add DuckDuckGo web search (`WebSearchClient`), greeting/acknowledgement handling, a reply eval guard (`_eval_career_reply`), and behavioral eval tests (`test_agent_evals.py`) to `AgentService.career_chat`.
- **Why:** Grounds career replies in live web context while preventing robotic echoes and off-spec replies.

### D31. Keep fallback behavior and model internals invisible in the UI
- **When:** day 4, interface
- **Choice:** Remove model names, `Ollama`/`.env` hints, critic diagnostics, and fallback/test buttons from the UI while keeping deterministic fallback silent behind the scenes.
- **Why:** Keeps the interface focused on the learner rather than backend implementation details.

### D32. Render Progress as borderless doughnut and bar charts
- **When:** day 4, interface
- **Choice:** Replace the text-only progress card and reschedule form on `/progress` with an overall progress bar, per-goal SVG doughnut chart, and lessons/steps bars in borderless cards.
- **Why:** Makes goal completion immediately scannable at a glance.

### D33. Independent profile skills, title-derived goals, and auto-created paths
- **When:** day 4, architecture
- **Choice:** Manage profile skills as independent tags, derive catalog skills from role/goal titles (`role_skills.py`), auto-create learning paths on goal save, and auto-add completed course skills to `ProfileSkill`.
- **Why:** Eliminates repetitive skill entry and keeps profiles continuously updated as courses finish.

### D34. Technology-specific lessons, strict note links, and profile strength radar
- **When:** day 4, data
- **Choice:** Upgrade `lessons.py` with concrete 10-lesson curricula (printing, data types, loops, pitfalls, testing), enforce strict domain validation on Note links, and add `GET /api/profiles/{id}/strength` rendered as a 6-domain SVG radar chart on Settings.
- **Why:** Makes courses genuinely educational and visualizes learner strengths across engineering areas.

### D35. Unify Path table with Notes and in-lesson note-taking
- **When:** day 4, interface
- **Choice:** Render paths as a 5-column table (`To learn`, `Average time needed`, `Notes`, `Progress`, `Actions`), merge Notes into `/path` with skill-filtered links, and add in-lesson note-taking while removing redundant per-lesson coach boxes.
- **Why:** Keeps schedules, lessons, and study notes connected in one streamlined workflow.
