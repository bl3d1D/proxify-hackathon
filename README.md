# Metamorphosis AI

A learning-path assistant for developers who should not have to start from zero. This repository is a Proxify hackathon entry.

**Stack:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite, pytest.  
**Interface:** Angular, TypeScript, and Tailwind. The interface calls the API. It does not decide which skills count.

The skill catalog is the unchanged `skills.json` from the hackathon starter. The original brief is in `docs/starter-README.md`.

## What works in this slice

You create an account with an email and a password. The first page is the goal, in two steps: the stack you use now, then the stack you want to learn and any skills you might want. One search adds a catalog skill or creates a name the catalog does not list. Save closes the steps and adds a new goal. Each goal keeps the stack it started from and the line to learn after it. The goals sit side by side. A step says what to learn first, such as going through Python before Django, instead of naming a parent. You can remove a skill from a goal's line. The order uses only parent links in the catalog. Path turns that line into a schedule from the weekly hours in Settings. A parent skill comes before the skill that needs it, and a sibling does not block the other. Startup stores ten lessons for every catalog skill, from the basics to a beginner level, and a path reads those rows. A name the catalog does not list is stored the same way the first time a step needs it. Start opens that skill's ten lessons. Each lesson ends with two or three questions. Every answer has to be right before the lesson counts. Progress shows the percentage of lessons learned toward that goal. Changing the hours, or recording missed days, moves only the steps that are left and updates Settings. Another goal keeps its own dates. Sign in later and the same goals come back. The first screen puts the logo and a short description beside the account form, and a narrow window shows only the form. After sign-in, the sidebar stays the full height of the window and the page beside it scrolls. Settings can change the name, the email, and the password. The API stores a password hash and checks a JWT on every profile request. One account cannot open another account's profile. The data stays in a local SQLite file.

The agent is not in this slice yet.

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

Open `http://127.0.0.1:4217`. The dev server listens on every interface so a forwarded port can reach it, and it proxies `/api` to the Python process.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest
ruff check app tests
```

The tests use a temporary database and do not need an API key.

Frontend service tests:

```bash
cd frontend
npm test
```

`src/app/services` holds the HTTP calls, one folder per service, with that service's tests beside it. `src/app/components` holds reusable controls and their styles. `src/app/pages` holds the features and is where those services and components are used.

## Configuration

Copy `backend/.env.example` to `backend/.env` only if you need to override the database path, CORS origins, or `JWT_SECRET`. Do not commit `.env`.
