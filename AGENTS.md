# Agent notes

Metamorphosis AI is a Proxify hackathon entry. The submitted stack is Python. Angular is the interface only.

## Do not

- Edit `skills.json` or `STACK_TIERS.md`. They are copies of the starter kit.
- Invent skill relationships. The only link in the catalog is `parent_id`.
- Put secrets, names, emails, or account ids in the repo, the work log, or logs.
- Squash, rebase, or force-push. The work log is tied to commit messages.
- Move matching, ordering, or agent decisions into the Angular app.

## Decisions

Record a real decision in `.worklog/README.md` in the same commit that carries it out. End that commit message with `Decision: D#`. Keep the work log under 200 lines.

## Checks

From `backend/`, with the virtualenv active: `pytest` and `ruff check app tests`.

The API and test suite must pass with no LLM key. When no key is set, the agent defaults to a local open-source Ollama endpoint and falls back deterministically if unavailable.
