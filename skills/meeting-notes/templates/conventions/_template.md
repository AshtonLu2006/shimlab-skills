# <Destination name>

Copy to `conventions/<slug>.md` when adding a destination. Every field is read on each run.

- **kind:** supervision | general
- **notion_page:** <page id> — <url> (child of Meeting Notes → Destinations)
- **index tag:** <exact select option name>
- **index title:** supervision → `<Topic> meeting` fixed; general → a distinct ≤ 8-word title per meeting
- **routes here when:** <title keywords; what content confirms it; what looks similar but goes elsewhere>

## Per-meeting page

- **Found how:** pre-created by the user (match on date) | created by the skill.
- **Title:** supervision → `Thur DD/MM/YYYY` (Mon Tue Wed Thur Fri Sat Sun) · general → `DD/MM/YYYY <short title>`.
- **If missing (pre-created only):** create with every section, prep section empty, flag `page-created`.

## Body

supervision (all toggle headings, children tab-indented):

```
## Discussion Plans {toggle="true"}        ← only if the user pre-creates pages; theirs, never touched
## <Person> Feedback {toggle="true"}
## Suggested modifications {toggle="true"}
## Next Steps {toggle="true"}
### Source link {toggle="true"}
```

general (plain headings):

```
One or two sentence summary of what the meeting covered and where it landed.
## Discussion
## Decisions & Suggestions
## Next Steps
### Source link {toggle="true"}
```

What each section holds:

- **<Person> Feedback / Discussion** — dense technical bullets with sub-bullets; backticked function,
  file and parameter names; attributions kept ("Scoop does the digging"); quotes and links preserved;
  conditionals preserved. Not smoothed prose. Nothing from the user's own prep is repeated here.
  Domain terms are written out in full ("spatially variable", never "SV") unless the abbreviation is
  itself the lab's term (e.g. ELBO, VI).
- **Suggested modifications / Decisions & Suggestions** — strict subset: concrete "change X to Y" or
  "decided Y". One bullet each.
- **Next Steps** — `- [ ]` items, imperative, no owners. Existing items stay as they are.
- **Source link** — children, tab-indented:
  ```
  	- [<meeting title>](<link>)
  	- Meeting id: `<id>`
  	- Start: <HHMM> · Duration: <duration>
  	- Written by meeting-notes on <DD/MM/YYYY>
  ```

## Style

<destination-specific vocabulary, conciseness level, what to always include or leave out>

- **Wording: ASD-STE100 (Simplified Technical English).** Write every line the skill adds in STE
  wording: short sentences, one fact or instruction per sentence, active voice, simple approved verbs,
  no idioms. This is a wording convention only: the grounding, completeness and Corrections rules
  still apply in full. Technical names, numbers and quotes stay exact. Existing lines (the user's or
  earlier runs') are not reworded.

## Corrections

Terms the transcriber commonly mishears for this destination. Apply while reading the transcript. New rows
arrive from the `Corrections` table on the Meeting Notes page once the user fills its `Verdict`
column (see SKILL.md step 8). Names under *Known, correct as heard* are never marked `[?]`.

| Heard | Correct |
|---|---|
| <mis-transcription, comma-separated variants> | <correct term> |

Known, correct as heard: <names>.

## Completeness

The grounding and completeness rule in SKILL.md (steps 3 and 5) applies in full: nothing outside the
transcript, every critical detail kept, coverage pass before presenting. Bar for this destination:
<what a complete note for this destination must always contain>

## Reference

`references/<slug>/transcript.md` — paired transcript excerpts → the bullet each became.
`references/<slug>/notes.md` — one finished page that is the target quality.
