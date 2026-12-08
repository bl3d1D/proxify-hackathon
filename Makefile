.PHONY: setup test lint check dev-backend dev-frontend worklog-check

setup:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
	cd frontend && npm install

test:
	cd backend && .venv/bin/pytest
	cd frontend && npm test

lint:
	cd backend && .venv/bin/ruff check app tests
	cd frontend && npm run build

worklog-check:
	@lines=$$(wc -l < .worklog/README.md); \
	echo ".worklog/README.md has $$lines lines (limit: 200)"; \
	test $$lines -lt 200

check: test lint worklog-check

dev-backend:
	cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8011

dev-frontend:
	cd frontend && npm start
