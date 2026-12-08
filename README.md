# Metamorphosis AI

A learning-path assistant for developers who should not have to start from zero. This repository is a Proxify hackathon entry.

**Stack:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite, pytest.  
**Interface:** Angular, TypeScript, and Tailwind. The interface calls the API. It does not decide which skills count.

The skill catalog is the unchanged `skills.json` from the hackathon starter. The original brief is in `docs/starter-README.md`.

## What works in this slice

You create an account with an email and a password. The first page is the goal, in two steps: the stack you use now, then the stack you want to learn and any skills you might want. One search adds a catalog skill or creates a name the catalog does not list. Save closes the steps and adds a new goal. Each goal keeps the stack it started from and the line to learn after it. The goals sit side by side. A step says what to learn first, such as going through Python before Django, instead of naming a parent. You can remove a skill from a goal's line. The order uses only parent links in the catalog. Path turns that line into a schedule from the weekly hours in Settings. A parent skill comes before the skill that needs it, and a sibling does not block the other. Startup stores ten lessons for every catalog skill, from the basics to a beginner level, and a path reads those rows. A name the catalog does not list is stored the same way the first time a step needs it. Start opens that skill's ten lessons. Each lesson ends with two or three questions. Every answer has to be right before the lesson counts. Progress shows the percentage of lessons learned toward that goal. Changing the hours, or recording missed days, moves only the steps that are left and updates Settings. Another goal keeps its own dates. Sign in later and the same goals come back. The first screen puts the logo and a short description beside the account form, and a narrow window shows only the form. After sign-in, the sidebar stays the full height of the window and the page beside it scrolls. Settings can change the name, the email, and the password. The API stores a password hash and checks a JWT on every profile request. One account cannot open another account's profile. The data stays in a local SQLite file.

## Agent feature and fallback

When a goal is scheduled into a learning path, the Python `AgentService` enriches each ordered step with tailored learning objectives and a practical exercise bridged from the developer's starting stack. A catalog-aware Critic verifies the model's JSON output to ensure every skill and `parent_id` dependency order is preserved with zero hallucinated skills. On the lesson screen, **Ask the coach** answers questions grounded in the current skill and starting stack.

- **Open-source local default (zero key):** With no `LLM_API_KEY` set, the backend defaults to a local Ollama OpenAI-compatible server at `http://127.0.0.1:11434/v1` (`qwen2.5:7b`).
- **Bring your own LLM via `.env`:** Set `LLM_API_KEY` (and optionally `LLM_BASE_URL` and `LLM_MODEL`) in `backend/.env` to connect OpenAI, OpenRouter, Groq, Together, Gemini OpenAI-compat, or any other OpenAI-compatible endpoint.
- **Deterministic fallback:** If the model is turned off, unreachable, times out, returns invalid JSON, or fails the Critic check, the API falls back cleanly (`ai_status: "fallback"`) with deterministic objectives, exercises, and study hints. Both Path and Lesson screens include a **Test fallback** action to demonstrate failure handling on screen.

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

The API applies Alembic migrations and loads `skills.json` when it starts. The database file is `backend/data/metamorphosis.db`.

Interface, on port 4317:

```bash
cd frontend
npm install
npm start
```

Open `http://127.0.0.1:4317`. The dev server listens on every interface so a forwarded port can reach it, and it proxies `/api` to the Python process.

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
