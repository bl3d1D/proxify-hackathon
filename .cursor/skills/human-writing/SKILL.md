---
name: human-writing
description: Write clear, human UI and product copy using Atlassian content foundations. Use when writing or editing interface text, labels, buttons, headings, empty states, errors, warnings, success messages, helper text, dates, or any customer-facing wording.
---

# Human writing

Write UI and product copy that is clear, literal, and easy to scan. The rules below follow the public [Atlassian content foundations](https://atlassian.design/foundations/content). They apply to interface text, not to internal notes.

For punctuation, lists, and date formats, read [reference.md](reference.md).

## Voice

The voice is bold, optimistic, and practical, with a wink only when someone has just succeeded.

- Bold: give enough direction to start, and accurate facts so people can decide. Turn this down for new people, errors, and warnings.
- Optimistic: say the one thing that helps right now, in the same words the rest of the product uses.
- Practical: be direct and short. Add a wink only on success, after trust exists. A wink is a small flourish, not a joke. Skip it if the message repeats often or someone may lose data.

Match the moment:

| Moment | Principle | Do |
| --- | --- | --- |
| Error, warning, new feature | Inform to build trust | Say what is happening and the next step. Be more prescriptive. |
| A choice or a lesson | Empower to inspire action | Give the best next step, not a lecture. |
| Confusion mid-task | Encourage people along the path | Show they are on the right path and what to do next. |
| Education, spotlight | Motivate by showing possibilities | Describe the result, not the problem. |
| Any UI text | Satisfy by meeting expectations | Say what they need, then stop. |
| Success | Delight | Confirm the outcome. Keep frequent successes plain. |

## Inclusive language

- Use plain words. No metaphors, idioms, or jargon.
- Do not claim an experience is easy.
- Use the pronouns a person gives you. If unknown, use they/them.
- Use person-first language when you cannot ask (`people with disabilities`). Use identity-first language when that person or community prefers it.
- Name a group the way that group names itself. Be specific rather than vague.
- Do not invent cheerful substitutes such as `differently abled`.
- `See`, `view`, and `watch` are fine when they are accurate. Prefer `turned off` or `unavailable` over `disabled` for a control state.
- Alt text is required when an image carries information. Keep it short, accurate, and the same every time that image appears. Decorative icons beside visible text stay unlabeled.
- Link and button text must say what it does. Do not hide the meaning in an accessible name while the visible label stays vague.
- Describe the step: `Create project (step 1 of 3)`, not `Step 1`.
- Ask only for data you need. Prefer one `Full name` field. Do not set one group as the default. Offer “prefer not to say” or a self-defined answer when asking about identity.

## UI mechanics

- US English (`color`, `organization`, `labeled`).
- Sentence case for titles, headings, menus, labels, and buttons. Capitalize proper nouns.
- Headings are statements, not questions, and they have no period. Start with a verb. Avoid the `-ing` form (`Add a page`, not `Adding a page`).
- Drop `a`, `an`, and `the` from buttons, labels, and action headings (`Create password`). Keep articles in empty states and longer explanations.
- Use contractions (`can't`, `you're`) with a curly apostrophe.
- Active voice. Present tense for what is happening. Past tense for a finished result (`Upload failed`, `File created`).
- Use `you` and `your` when advising someone or when something is theirs. Use `we` in errors so the person is not blamed. Otherwise skip pronouns.
- Digits, not words (`8 characters`). Write out a number that starts a sentence, and write out `zero` and `one` when a digit could be misread. Use `1,000` with a comma. Write ranges with `to` (`1 to 4`, `Step 1 of 2`).
- Bold the name of a static control in a step (`Go to **Settings**, then **Link work item**`). Use `then`, not `>`.
- No exclamation marks in UI copy.
- Periods end complete sentences in helper text, messages, and notifications. No periods on headers, tooltips, field labels, or menu names.
- One space after a period.
- Do not use `e.g.`, `i.e.`, `etc.`, or `&` in customer-facing copy. Spell the feature name in full.
- Shorten or wrap text instead of truncating it. If user content must truncate, show the full text in a tooltip and put the ellipsis against the last character (`Work in pro…`).
- File and directory names use monospace.

## Messages

People scan. One to two sentences. The title must make sense alone. Do not repeat the title in the body. Do not invent a cause. Buttons are one or two words, an imperative verb (`Save`, `Remove`, `Create`), never `OK` or `Done`. Always offer a way to dismiss or cancel when there is a choice.

### Error

Something already went wrong. Title is about three or four words and does not say what to do. Body says what happened, what to do, and what happens if they do not. Put the likely fix first and a backup (such as contact support) second. No `please` or `sorry` unless the loss cannot be undone. No wink.

### Warning

Something may go wrong if they continue. Title states the condition (`Your bill may increase`), not a joke. Body says the risk, the action, and the result of doing nothing. Say whether the action can be undone. No wink.

### Success

Confirm what finished. Do not title it `Success` or `successfully`. No exclamation mark. A few words of praise, then the result, how to undo it if needed, and the next step. Skip the button unless there is a real follow-up. Frequent successes stay plain.

### Empty state

Say why it is empty and what they can do next, or celebrate a finished task if there is nothing to do. A first-time blank screen should invite them to try the feature. Title can carry a small wink. The button matches the title.

### Information

Say why it matters, then stop. Do not block the task.

### Feature discovery

Lead with the benefit (`Find your work faster`), not the feature name (`New search`). Say what changed and invite them to try it. A small wink is fine.

## Accessibility for copy

- Simple words. Descriptive links. Key facts come first.
- Illustrations in messages have alt text.
- Do not use color or an icon as the only cue. The words must carry the meaning.
