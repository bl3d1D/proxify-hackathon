# Work log

Record the decisions that shaped your solution, and why you made them. Pick real choices you had to weigh, not every small step. Judges and reviewers read this alongside your code, demo and agent files.

Keep it short: a few lines per field is enough. Don't put your name or other personal details in this file.

## Linking decisions to your git history

Every decision must be traceable in your commits. Follow these three rules:

1. **Give each decision an ID**: `D1`, `D2`, `D3`, and so on, in the order you make them.
2. **Log it when you make it.** Add the entry to this file in the same commit as the first code that carries the decision out, or in an earlier commit. Don't write the log at the end.
3. **Tag every commit that carries the decision out** with a trailer on the last line of the commit message:

   ```
   Add retry wrapper for outbound HTTP calls

   Decision: D4
   ```

   A commit that carries out more than one decision gets one trailer line per decision.

Don't squash, rebase or force-push your history, because that removes the link between this log and your code.

Check your links before you submit:

```
git log --grep="Decision: D4" --oneline
git log --oneline -- .worklog/README.md
```

The first command should list the commits for that decision. The second should show this file growing over the five days, not appearing in one commit at the end.

## About your build

| | |
|---|---|
| Stack you built in | Python |
| Interface (API, CLI, UI, other) | API and Angular UI |
| Coding agent(s) and model(s) | Cursor Grok 4.7 |
| LLM used in the agent feature | Not in this slice |
| Extensions built, if any | None yet |

## Decisions

### D1. Submit Python, and keep Angular as a client

- **When:** day 1
- **Area:** architecture
- **Context:** The assigned stack is Python. The daily stack is JavaScript and React. The entry is discarded if it is built in a stack that was not assigned. The product still needs a screen a judge can watch.
- **Options considered:** a Python-rendered UI; a React UI; an Angular UI that only calls the API.
- **Choice:** FastAPI owns the data and the rules. Angular is the interface. The submission form names Python. The product name is Metamorphosis AI.
- **Why:** Any interface is allowed. Putting transfer rules in TypeScript would make the judged code the home stack. Angular avoids the daily React codebase without moving logic out of Python.
- **Agent's role:** The agent proposed a Python UI first, then a React UI. The Angular client and the Python boundary were chosen in review and the agent was told to follow that split.
- **Commits:** filled in after the profile-slice commit is known
- **Looking back:** Too early to revisit.

### D2. Use synchronous SQLAlchemy sessions

- **When:** day 1
- **Area:** architecture
- **Context:** FastAPI is often written with async routes. SQLite is a local file and does not benefit from an async driver here.
- **Options considered:** async SQLAlchemy inside async routes; sync sessions and plain `def` routes.
- **Choice:** sync sessions, sync routes, Alembic for the schema.
- **Why:** A blocking call inside `async def` stalls the event loop. Sync routes match SQLite and keep the tests free of an event-loop plugin. The trade-off is that a later LLM client must not pretend the database is async.
- **Agent's role:** The agent recommended this and implemented it. It was kept after checking that the hackathon scores idiomatic Python more than an async style.
- **Commits:** filled in after the profile-slice commit is known
- **Looking back:** Too early to revisit.

### D3. Treat the copied skill file as a closed tree and nothing more

- **When:** day 1
- **Area:** data
- **Context:** The starter catalog has only `id`, `name`, and `parent_id`. The product brief talks about transferable skills that are not in that file.
- **Options considered:** extend the file with transfer edges; keep the file byte-for-byte and derive nothing until a later slice; load it unchanged and reject a broken tree at startup.
- **Choice:** Copy `skills.json` unchanged. Validate that every parent exists and that there are no cycles. Seed those rows into SQLite. Preset buttons may only use ids the file contains.
- **Why:** Inventing edges would disagree with the official catalog and would be work the rubric cannot credit. A startup check means a bad copy cannot boot quietly.
- **Agent's role:** The agent was instructed not to invent the schema. It added the closed-tree test and the blob check against the starter file.
- **Commits:** filled in after the profile-slice commit is known
- **Looking back:** Too early to revisit.

## Anything else

Profile rows are the users. There is no login. The browser stores the active profile id, and the SQLite file stores the profile. Goals, paths, and the agent are later slices.
