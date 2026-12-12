# Metamorphosis AI

A learning-path assistant for developers who should not have to start from zero. This repository is a Proxify hackathon entry.

**Stack:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite, pytest.  
**Interface:** Angular, TypeScript, and Tailwind. The interface calls the API. All skill matching, scheduling, radar scoring, and agent logic live in Python.

The skill catalog is the unchanged `skills.json` from the hackathon starter. The original brief is in `docs/starter-README.md`.

## What the app does

- **Accounts & Profile Strength:** Sign up or sign in with email and password (hashed passwords + JWT auth, isolated per account). Add or remove your current skills independently as searchable tags with proficiency levels. Settings displays a 6-domain **Profile Strength Radar Chart** (Frontend, Backend, DevOps, Data & AI, Mobile, QA & Testing) alongside your name, weekly study hours, and sign-in controls.
- **Role-Derived Goals & Gap Analysis:** Create a goal by role or title (for example, *"Become a DevOps Engineer"* automatically derives `Docker`, `Kubernetes`, `GitHub Actions`, `Terraform`, `Linux`, and `AWS`) or pick specific skills and upskill targets. Gap analysis uses only `parent_id` links from `skills.json`.
- **Auto-Created Paths, Lessons & Notes:** Saving a goal automatically schedules a learning path based on your weekly hours. The **Path** page shows each goal as a compact table (`To learn`, `Average time needed`, `Notes`, `Progress`, `Actions`) merged with your study notes (with strict `http`/`https` domain validation). Opening a skill starts 10 technology-specific lessons (printing, data types, loops, pitfalls, testing, and practice) with in-lesson note-taking. Completing a course automatically adds or upgrades that skill on your profile.
- **Progress Check & Live Path Changes:** The **Progress** page renders borderless overall and per-goal doughnut/bar charts, shows what comes **Up next**, and reflects path changes live. Adding or removing uncompleted steps on `/path`—or changing weekly hours in Settings—updates remaining steps automatically while preserving all completed lessons.

## Agent feature and fallback

- **Path enrichment & catalog critic:** When scheduling a path, `AgentService` enriches ordered steps with tailored objectives and hands-on exercises and verifies output against the catalog (`parent_id` order, zero hallucinated skills).
- **Floating Career Coach:** Accessible across all signed-in pages via a persistent floating drawer backed by SQLite history (`career_messages`), full user context, DuckDuckGo web search (`WebSearchClient`), and an output quality guard (`_eval_career_reply`) verified by `backend/tests/test_agent_evals.py`.
- **Zero-lock-in local default & silent fallback:** With no `LLM_API_KEY` set, the backend defaults to local Ollama (`http://127.0.0.1:11434/v1`, `qwen2.5:7b`), or connects to any OpenAI-compatible provider configured in `backend/.env`. If the model is disabled, unreachable, times out, or fails validation, the backend falls back deterministically so the app always succeeds.

## Run it locally

Two processes. Use Python 3.12 or newer, and Node 22.

You can use the root `Makefile` (`make setup`, `make dev-backend`, `make dev-frontend`, `make check`) or run each process directly:

API, on port 8011:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --host 127.0.0.1 --port 8011
```

The API applies Alembic migrations and seeds `skills.json` + 10 lessons per catalog skill on startup. The database file is `backend/data/metamorphosis.db`.

Interface, on port 4317:

```bash
cd frontend
npm install
npm start
```

Open `http://127.0.0.1:4317`. The dev server proxies `/api` to the Python process.

## Tests

```bash
make check
```

Or run individually:

```bash
cd backend && source .venv/bin/activate && pytest && ruff check app tests
cd frontend && npm test && npm run build
```

The tests use a temporary database and pass with no API key.

## Configuration

Copy `backend/.env.example` to `backend/.env` to override the database path, CORS origins, `JWT_SECRET`, or LLM provider settings (`LLM_ENABLED`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`). Never commit `.env`.
