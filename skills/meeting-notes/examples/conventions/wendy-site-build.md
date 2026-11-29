# Wendy Site Build

Example only (invented). Mirrors a real supervision destination with an individual bucket and a group bucket.

- **kind:** supervision
- **notion_page:** <page id> — <url>
- **index tag:** `Wendy Site Build`
- **index title:** `Site build meeting` (a distinct title only when the meeting is explicitly not the routine one)
- **routes here when:** title contains Wendy / site build / town hall. Content: the town hall build, bricks, mortar, the crane, the schedule, the council inspection.

## Two buckets on the page

- **Individual Meeting Notes** (heading `## Individual Meeting Notes`): 1:1 meetings with Wendy. *Per-meeting page*, *Body* and *Style* below apply.
- **Team Building Meetings** (heading `## Team Building Meetings`, bottom of the page): crew meetings. See § Group.

## Per-meeting page

- **Found how:** pre-created by the user before the meeting. Match on the meeting date: a child of the destination page whose title parses to that date (`Tue 24/11/2026`; tolerate `Tues`, missing weekday, `-` or `.` separators).
- **Title:** `Tue DD/MM/YYYY`.
- **If missing:** create it with all four toggles, `Discussion Plans` empty, flag `page-created`.

## Body

```
## Discussion Plans {toggle="true"}        ← the user's prep. Never touched.
## Wendy Feedback {toggle="true"}          ← filled
## Suggested modifications {toggle="true"} ← filled
## Next Steps {toggle="true"}              ← filled
### Source link {toggle="true"}            ← appended once
```

## Style

- Site vocabulary as the crew uses it: course (a row of bricks), mortar batch, safe load, boom length, first fix, spoil heap.
- Wendy's suggestions are things to try, phrased that way ("try X and see whether Y").
- Numbers, dimensions and quantities copied exactly.
- Wendy Feedback is the longest section. Suggested modifications is 1–4 bullets. Next Steps is everything either person said they would do, as `- [ ]`, no owners.
- **Wording: ASD-STE100.** Short sentences, one fact per sentence, active voice. Names, numbers and quotes stay exact. Existing lines are not reworded.

## Corrections

| Heard | Correct |
|---|---|
| Scoup, scoup | Scoop |
| loft e, lofty (lower case) | Lofty |
| morter | mortar |

Known, correct as heard: Wendy, Muck, Dizzy, Roley, Bob.

## Completeness

Bar for this destination: every suggestion Wendy makes and the reason she gives; every number, quantity and date; every safety point; every to-do from either side.

## Group

- **Page:** created by the skill, `DD/MM/YYYY <short title>` (≤ 8 words), moved under `## Team Building Meetings`.
- **Body:** general kind (summary line / `## Discussion` / `## Decisions & Suggestions` / `## Next Steps` / `### Source link` toggle). Attribute by speaker name.
- **Index:** Destination `Wendy Site Build`, Title fixed `Team building meeting`.

## Reference

`references/wendy-site-build/transcript.md` (paired excerpts), `notes.md` (an approved page).
