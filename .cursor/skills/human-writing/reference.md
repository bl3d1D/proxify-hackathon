# Grammar, punctuation, and dates

Use these when the main skill is not specific enough. Source: [Atlassian content foundations](https://atlassian.design/foundations/content).

## Lists

Keep a list to six items. Split longer lists.

- Bullets are for items whose order does not matter. Phrase them in parallel. No commas or periods on fragments.
- Fragments: lowercase, no final period, and a lead-in sentence that ends with a colon.
- Complete sentences in a bullet list: capital letter, period, and no colon on the lead-in.
- Numbered steps: capital letter and a period on every item. Order matters.

## Punctuation

- Possession: `a week's time`, `three weeks' time`, `James's work items`. Curly apostrophe. No apostrophe on plural abbreviations (`1990s`, `DVDs`).
- Oxford comma: `Jira, Confluence, and Loom`.
- Colon introduces a list, not a heading.
- Prefer two sentences over an em dash. If you use one, it is a spaced em dash (—).
- Hyphenate compound modifiers (`system-wide update`). Do not hyphenate `very` or `-ly` adverbs (`widely communicated`). Hyphenate when the unhyphenated word changes meaning (`re-sign`, not `resign`).
- Ellipsis is the single character `…`, with no spaces, except inside a shortened quotation (` … `).
- UI quotes are single and curly (`‘ ’`) unless the string is code. Long-form quotes use double curly quotes (`“ ”`). Do not use quotes for emphasis. Bold the UI name instead.
- A link that ends a sentence keeps the period outside the link.

## Dates and times

Do not hardcode a localized date or time. Name the format length and let the locale format it.

| Length | Date | Time |
| --- | --- | --- |
| Full | Sunday, August 14, 2028 | 3:30:10 p.m. Pacific Standard Time |
| Long | November 8, 2008 | 11:18:30 p.m. PST |
| Medium | Sep 26, 1952 | 8:50:28 a.m. |
| Short | Avoid. If required for data, use `YYYY-MM-DD` | 2:40 p.m. |

- Months and weekdays are capitalized. Abbreviations are the first three letters (`Sep`, `Mon`). `May` stays `May`.
- No ordinals in dates (`August 14`, not `August 14th`).
- Ranges use `to` (`2014 to 2015`). After `between`, use `and`. Financial years are the exception (`FY2008-09`).
- `a.m.` and `p.m.` are lowercase, with periods, and a space before them (`6:30 a.m.`).
- A range in the same half of the day states the period once (`6:30 to 10 p.m.`). A range that crosses noon states both (`10 a.m. to 2 p.m.`).
- Prefer `noon`, `midday`, or `midnight` over `12 a.m.` or `12 p.m.`.
- No leading zero on the hour (`5:29`, not `05:29`), except 24-hour time (`00:00` to `23:59`) for outages and security.
- Do not write `fortnightly`, `bimonthly`, or `biannual`. Write `every 2 weeks`, `twice a month`, or `every 2 months`.

### Relative time

Show the exact timestamp in a tooltip.

| When | Say | Tight space |
| --- | --- | --- |
| A few seconds ago | just now | now |
| Under a minute | a minute ago | 1 m |
| Under an hour | x minutes ago | x m |
| One hour | 1 hour ago | 1 h |
| Under a day | x hours ago | x h |
| One day | yesterday | 1 d |
| 2 to 6 days | x days ago | Aug 8 |
| 7 days or more | August 8, 2018 | Aug 8 |
| In a few seconds | shortly | now |
| In a minute | In 1 minute | in 1 m |
| In under an hour | In x minutes | in x m |
| In one hour | In 1 hour | in 1 hr |
| Tomorrow | tomorrow | Aug 8 |
| In 2 to 7 days | In x days | Aug 8 |
| Further ahead | August 8, 2018 | Aug 8 |
