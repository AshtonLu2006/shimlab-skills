# Miscellaneous

Example only (invented).

- **kind:** general
- **notion_page:** <page id> — <url> (setup fills this)
- **index tag:** `Miscellaneous`
- **index title:** a distinct ≤ 8-word title per meeting (also the page title after the date)
- **routes here when:** no other destination's keyword is in the title and no fallback rule fired.

## Categories (toggles on the Miscellaneous page)

Pick one from the content; the page tag goes inside that category's toggle. Add categories with `meeting-notes update`.

| Category | Signals |
|---|---|
| Uncategorized | none of the above; raise flag `uncategorized` |

## Per-meeting page

- **Found how:** created by the skill as a child of the destination page, then its `<page>` tag is moved inside the category's toggle heading. A child anywhere on the page whose Source link holds the same meeting id → compare-and-supplement.
- **Title:** `DD/MM/YYYY <short title>`, the same ≤ 8-word title as the index row.

## Body

```
One or two sentence summary of what the meeting covered and where it landed.
## Discussion
## Decisions & Suggestions
## Next Steps
### Source link {toggle="true"}
```

Section contents and the Source link layout: as `conventions/_template.md`, general kind.

## Style

- Technical bullets, attributions, exact names and figures, conditionals kept. Advice sessions keep the reasoning behind the advice, not just the conclusion.
- **Wording: ASD-STE100 (Simplified Technical English).** Write every line the skill adds, including the summary line, in STE wording: short sentences, one fact or instruction per sentence, active voice, simple approved verbs, no idioms. Names, numbers and quotes stay exact. Existing lines are not reworded.

## Corrections

| Heard | Correct |
|---|---|

Known, correct as heard: none yet.

## Completeness

The grounding and completeness rule in SKILL.md (steps 3 and 5) applies in full. Bar for this destination: every concrete number and date; every anecdote that carries advice; every offer and who made it.

## Reference

`references/miscellaneous/notes.md`: paste one approved page after the first run.
