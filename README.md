# Metamorphosis AI

A learning-path assistant for developers who should not have to start from zero. This repository is a Proxify hackathon entry.

**Stack:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite, pytest.  
**Interface:** Angular, TypeScript, and Tailwind. The interface calls the API. It does not decide which skills count.

The skill catalog is the unchanged `skills.json` from the hackathon starter. The original brief is in `docs/starter-README.md`.

## What works in this slice

You can create a developer profile, set weekly learning time, and add skills from the catalog or a custom name the catalog does not list. Creating a profile returns a key once. This browser stores that key. The API stores only a hash of it, and every later read or change must send the key. Another browser cannot open the profile, and there is no list of other people. The profile itself stays in a local SQLite file. There is no password login.

Goals, gap analysis, the learning path, and the agent are not in this slice yet.

## Run it locally

Two processes. Use Python 3.12 or newer, and Node 22.

API, on port 8011:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --host 127.0.0.1 --port 8011
```

The API applies Alembic migrations and loads `skills.json` when it starts. The database file is `backend/data/metamorphosis.db`.

Interface, on port 4217:

```bash
cd frontend
npm install
npm start
```

Open `http://127.0.0.1:4217`. The dev server proxies `/api` to the Python process.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest
ruff check app tests
```

The tests use a temporary database and do not need an API key.

## Configuration

Copy `backend/.env.example` to `backend/.env` only if you need to override the database path or CORS origins. Do not commit `.env`.
