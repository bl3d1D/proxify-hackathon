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
- **Commits:** a2a2181

### D2. Use synchronous SQLAlchemy sessions

- **When:** day 1
- **Area:** architecture
- **Context:** FastAPI is often written with async routes. SQLite is a local file and does not benefit from an async driver here.
- **Options considered:** async SQLAlchemy inside async routes; sync sessions and plain `def` routes.
- **Choice:** sync sessions, sync routes, Alembic for the schema.
- **Why:** A blocking call inside `async def` stalls the event loop. Sync routes match SQLite and keep the tests free of an event-loop plugin. The trade-off is that a later LLM client must not pretend the database is async.
- **Agent's role:** The agent recommended this and implemented it. It was kept after checking that the hackathon scores idiomatic Python more than an async style.
- **Commits:** a2a2181

### D3. Treat the copied skill file as a closed tree and nothing more

- **When:** day 1
- **Area:** data
- **Context:** The starter catalog has only `id`, `name`, and `parent_id`. The product brief talks about transferable skills that are not in that file.
- **Options considered:** extend the file with transfer edges; keep the file byte-for-byte and derive nothing until a later slice; load it unchanged and reject a broken tree at startup.
- **Choice:** Copy `skills.json` unchanged. Validate that every parent exists and that there are no cycles. Seed those rows into SQLite. Preset buttons may only use ids the file contains.
- **Why:** Inventing edges would disagree with the official catalog and would be work the rubric cannot credit. A startup check means a bad copy cannot boot quietly.
- **Agent's role:** The agent was instructed not to invent the schema. It added the closed-tree test and the blob check against the starter file.
- **Commits:** a2a2181

### D4. Give each profile a secret the browser keeps

- **When:** day 1
- **Area:** data
- **Context:** The profile list let any visitor open another profile by id.
- **Options considered:** a password login; hide the list in the UI and leave the API open; a random key stored only as a hash.
- **Choice:** Creating a profile returns a key once. The API stores a hash. Later reads and changes must send that key. A wrong key is the same 404 as a missing profile. The UI has no profile switcher.
- **Why:** A password system is still out of scope. Hiding the list would not stop a request that guesses an id. The trade-off is that clearing the browser key locks that profile out of this browser too.
- **Agent's role:** The user required this isolation. The agent added the key, the tests, and removed the switcher.
- **Commits:** 5f9f341
- **Looking back:** Replaced by D5. A key that lives in one browser cannot be typed in on a later visit.

### D5. Save the profile on an account with JWT login

- **When:** day 1
- **Area:** data
- **Context:** The browser key from D4 is gone if the person uses another browser or clears site data. They asked to return to the profile later.
- **Options considered:** keep the browser key and also add accounts; a server session cookie; email, a password hash, and a JWT.
- **Choice:** Register creates an account and its profile. Login checks the password hash and returns a JWT. Profile routes accept only that account's token. A wrong password and an unknown email return the same error.
- **Why:** The account is what they can type again later. The token tells the API which account is calling, and it cannot open another account's profile. The trade-off is a local JWT secret until a deployment sets `JWT_SECRET`.
- **Agent's role:** The user asked for a register and login form and JWT. The agent replaced the browser key with that account.
- **Commits:** eebd283

### D6. Split the Angular client into services, components, and pages

- **When:** day 1
- **Area:** architecture
- **Context:** HTTP calls, the screen, and the markup all lived in one profile folder.
- **Options considered:** keep the generated Angular layout; group files by feature only; group by services, components, and pages.
- **Choice:** Each service folder holds its HTTP calls and tests. Each component folder holds one reusable control and its styles. Pages are the features and call those services and components.
- **Why:** Goals and the learning path need a place to land without mixing API calls into the screen. The trade-off is more files for a still-small screen.
- **Agent's role:** The user asked for this split. The agent moved the files and added the service tests.
- **Commits:** ed2fe03

### D7. Put the signed-in app in a sidebar

- **When:** day 1
- **Area:** interface
- **Context:** After login, logout sat in the page header. The user asked for a logo, a sidebar, and a place to edit private account data.
- **Options considered:** one scrolling screen with a settings card; a sidebar whose links are routes.
- **Choice:** The first screen shows the logo and the account form. After login, a sidebar shows the logo, the person's name, feature links, and logout at the bottom. Settings is its own route for the name, email, and password. Another feature is another link in that list.
- **Why:** The skill profile and the private account are different jobs. A route list is where later pages attach. The trade-off is a second screen before the learning path exists.
- **Agent's role:** The user supplied the logo and asked for the sidebar and settings. The agent built them.
- **Commits:** 5415856

### D8. Scroll the page, not the sidebar

- **When:** day 1
- **Area:** interface
- **Context:** The profile had a side card whose job was to save. The window scrolled as one piece, so the sidebar moved with it. The sign-in screen stacked the logo on the form, and the sidebar name wrapped under the logo.
- **Options considered:** keep the save card and scroll the whole window; drop that card, lock the sidebar to the window, and scroll only the page.
- **Choice:** The skill list stays on the profile page, and the side save card is gone. The sidebar fills the window height and the page beside it scrolls. The sign-in screen puts the logo and description on the left and the form on the right. A narrow window shows only the form, and stacks a short sidebar above the scrolling page. The sidebar logo and the name sit on one line.
- **Why:** The account already keeps the profile, so the side card was in the way. A fixed sidebar keeps navigation and logout in place while a long profile scrolls. The trade-off is that a phone cannot give the sidebar the full screen and still show the page.
- **Agent's role:** The user asked for this layout. The agent built it.
- **Commits:** f790924

### D9. Keep the name and weekly hours in settings

- **When:** day 1
- **Area:** interface
- **Context:** The profile page still had a developer card. It asked for a name that settings already stores, and for the weekly hours.
- **Options considered:** leave the hours on the profile; move the hours to settings and drop the card.
- **Choice:** Settings holds the name and the weekly hours. The profile page is the skill list. Saving skills does not change the name or the hours.
- **Why:** The user said the developer card does not belong on the profile. The name was already in settings, so only the hours had to move. The trade-off is that changing hours and changing a skill are two saves.
- **Agent's role:** The user asked for this move. The agent made it.
- **Commits:** 8339114

### D10. Classify the gap only from parent links

- **When:** day 1
- **Area:** data
- **Context:** The gap has to start from the skill graph. The catalog's only link is `parent_id`. The goal belongs to the signed-in account.
- **Options considered:** invent transfer edges between skills; classify skip, refresh, foundation, partial, related, and unrelated from parent links and the levels already stored.
- **Choice:** A parent is a prerequisite. A sibling is not. React.js toward Angular is related, because they share JavaScript and are not the same skill. JavaScript against Python is unrelated. Added and removed skills are stored on that analysis, not as new catalog rows.
- **Why:** D3 forbids inventing edges. The parent link is the only relationship the file has. The trade-off is that a role name does not imply skills by itself. The person picks the skills the goal needs.
- **Agent's role:** The approved plan specified these classes. The agent implemented them on the account from D5.
- **Commits:** 784469e

### D11. Start on the goal, in two steps

- **When:** day 1
- **Area:** interface
- **Context:** After sign-in the first page was the profile, and the goal was a separate form. The profile link sat beside the goal even though those skills are the start of the goal.
- **Options considered:** keep the profile page and only change where sign-in lands; fold the current stack into the goal as the first step.
- **Choice:** The goal is the first page. The sidebar has no profile link. Two steps: the stack you use now, then the stack you want to learn and any skills you might want. Both are saved together at the end. The account still stores the current stack on the profile, because the gap reads it from there.
- **Why:** The user said the profile link does not make sense, and asked for the current stack and the goal as steps with one save. The trade-off is that name and hours stay on Settings, and there is no separate page for skills.
- **Agent's role:** The user asked for this flow. The agent built it.
- **Commits:** 4bc1dee

### D12. Require a current stack, and do not suggest this product's stack

- **When:** day 1
- **Area:** interface
- **Context:** Next was available on an empty current stack. The first choices on the goal were Angular frontend and Python API.
- **Options considered:** leave those two stacks as shortcuts; remove them from the choices shown before a search, and require one current skill before Next.
- **Choice:** Next stays off until the current stack has a skill. Angular and Python are not offered as starting choices. This product is built with that stack, so it is not a neutral suggestion. Search can still find those skills.
- **Why:** The user asked for both. The trade-off is that a person who does use Angular or Python types the name instead of tapping a shortcut.
- **Agent's role:** The user asked for this. The agent made it.
- **Commits:** 1569c31

### D13. Close the steps and show the map

- **When:** day 1
- **Area:** interface
- **Context:** After save, the steps stayed on screen and the result was separate lists.
- **Options considered:** leave the steps above those lists; close the steps and show one ordered map.
- **Choice:** Save hides the steps. The map is the order to learn, a parent before the skill that needs it. Add new goal opens the steps again for more current skills and another goal, on the same map.
- **Why:** The user asked for the steps to close, a button for another goal, and a map to follow.
- **Agent's role:** The user asked for this. The agent built it.
- **Commits:** 931cf8a
### D14. Cancel leaves the steps and returns to the map

- **When:** day 1, interface
- **Choice:** Cancel on either step closes them and shows the map again. Skills added in that visit are dropped. The first goal has no map yet, so Cancel is hidden then.
- **Why:** The user asked to leave the steps and return to the previous screen.
- **Agent's role:** The user asked for this. The agent added it.
- **Commits:** 3e12bcd

### D15. Load the map before the stepper; empty skills on a new goal

- **When:** day 1, interface
- **Choice:** The page waits for saved goals before it picks the map or the steps. Add new goal starts with an empty stack list, not the profile copy. The stepper and the step card render together.
- **Why:** The user saw the stepper flash before the map, and pre-filled skills when adding another goal.
- **Agent's role:** The user reported this. The agent fixed it.
- **Commits:** b0753a9

### D16. Each goal keeps the stack it started from

- **When:** day 1, data
- **Choice:** Save always creates a new goal. The current stack is stored on that goal, and the gap is classified against it. The page lists each goal with its own start and its own line. A later goal does not change an earlier one. A goal with no starting stack still uses the profile.
- **Why:** The user asked for a new entry per goal, with the starting stack and the path, instead of adding onto the current map.
- **Agent's role:** The user asked for this. The agent stored the start on the goal and split the map.
- **Commits:** 0ed4065

### D17. One search, and parents only on the saved goal

- **When:** day 1, interface
- **Choice:** One search list. A catalog name is that skill. Any other name is created from the same list. The list does not say which skill sits under which. That parent shows on the saved goal. Clickable links underline on hover.
- **Why:** The user asked for one dropdown, for "Django under Python" only after the goal exists, and for links to underline.
- **Agent's role:** The user asked for this. The agent made it.
- **Commits:** 0ed4065

### D18. Goals sit side by side, and the path speaks in steps

- **When:** day 1, interface
- **Choice:** Saved goals line up across the page. A step says what to learn first, such as going through Python before Django, instead of saying one skill is under another.
- **Why:** The user asked to stop wasting vertical space, and to replace catalog wording with learning advice.
- **Agent's role:** The user asked for this. The agent changed the layout and the sentences.
- **Commits:** de8a234

### D19. Smaller buttons, plain step headers

- **When:** day 1, interface
- **Choice:** Buttons use a short padding so they sit close to their label. A step header is only its title. The active title is underlined. No number, box, or border.
- **Why:** The user asked for tighter buttons and a simple stepper.
- **Agent's role:** The user asked for this. The agent changed the styles.
- **Commits:** b87a1d4, 850c137, dd4e3ed

### D20. Drop APIs the goal screen does not call

- **When:** day 1, API
- **Choice:** Remove goal edit, goal skill replace, gap skill add, and skill presets from the HTTP API. The Angular client only creates goals, runs the gap, lists goals, and removes a stop. Settings still patches the profile. Profile skill routes stay for tests and for goals saved without a starting stack.
- **Why:** The review found dead routes and client methods after each goal started carrying its own stack.
- **Agent's role:** The user asked to remove unused APIs and frontend calls.
- **Commits:** 3e70c83

### D21. A path is a schedule of the latest gap

- **When:** day 1, data
- **Choice:** Each goal can be scheduled from its latest included missing and refresh items. A parent step blocks the child. A sibling does not. A week holds the profile's weekly minutes. Completing a step, or moving the week, is stored as a progress event. A new budget or missed days move only the steps that are left, and the budget is written back to the profile. The model is not called.
- **Why:** Slice 3 is the path and progress, on the goals slice 2 already saved.
- **Agent's role:** The user asked to start slice 3. The agent built the schedule and the two pages.
- **Commits:** 0ef7412

### D22. Lessons mark progress toward the goal

- **When:** day 1, interface
- **Choice:** Start opens ten lessons for that skill, from the basics to a beginner level. Each lesson ends with two or three questions. Every answer has to be right before the lesson is saved. Progress shows the percentage of lessons learned toward that goal. The tenth lesson finishes the skill and opens the next one.
- **Why:** The user asked for lessons, questions, and a percentage on the progress page.
- **Agent's role:** The user asked for this. The agent built the lessons and the percentage.
- **Commits:** 4166999

### D23. A top bar on a phone, a slimmer column below a laptop

- **When:** day 2, interface
- **Choice:** Below a laptop width the side column is narrower. On a phone it becomes a top bar. A menu button opens the links, and choosing one closes it.
- **Why:** The user asked for a hamburger top bar on mobile and a smaller sidebar on smaller screens.
- **Agent's role:** The user asked for this. The agent changed the shell.
- **Commits:** a2fb59c

### D24. Store ten lessons for every catalog skill

- **When:** day 2, data
- **Choice:** The Python lesson builder still writes the ten lessons. Startup saves them for every catalog skill, with their questions. A path reads those rows. A custom name is saved the same way the first time a step needs it. Which lessons a person has passed stays a separate row on that person's step.
- **Why:** The user asked for the lessons to be in the database so any path is ready before it is opened.
- **Agent's role:** The user asked for this. The agent stored the lessons the builder already produced.
- **Commits:** 70b0a3d

### D25. One teal SaaS palette

- **When:** day 2, interface
- **Choice:** The screens use one sans typeface, a mint page, white cards, teal actions, and an orange label. Borders stay visible. Button text on teal is black, because white falls short of the contrast bar. The butterfly logo stays the brand mark.
- **Why:** The user asked for a consistent, professional SaaS look.
- **Agent's role:** The user asked for this. The agent applied it across the existing screens.
- **Commits:** 726a55f

### D26. A connected stepper on the goal

- **When:** day 2, interface
- **Choice:** The goal’s two steps are a track of circles. The step you are on is filled, with a ring. A step you have passed shows a check and a teal connector. A step you cannot open yet stays quiet and is not clickable.
- **Why:** The user asked to replace the underlined step labels. A track shows which step is current and which one is already done.
- **Agent's role:** The user asked for this. The agent redrew the existing step control.
- **Commits:** a47d462

## Anything else

An account owns one profile. The password is stored as a hash, and the browser stores the JWT. Each saved goal is its own map. Path schedules it, and lessons count toward that goal. The agent is still later.
