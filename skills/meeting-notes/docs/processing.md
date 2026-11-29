# Axis 2: how the notes are written

`SKILL.md` holds the rules that are the same for all users. Your own files in `~/.config/shimlab-skills/meeting-notes/` hold the rules that are different for each user. Change your files. Do not change `SKILL.md`.

## The rules in `SKILL.md`

- **Grounding.** Each sentence in the notes comes from the transcript or the summary. The agent does not add facts from other sources.
- **Completeness.** The notes keep all names, numbers, dates, file names, function names, conditions and who said what. The agent removes only social talk.
- **Coverage pass.** Before it shows the draft, the agent reads the full transcript again. For each important part, it finds the line in the draft that holds it, or adds a line.
- **Compare and supplement.** If a page already has notes (yours, or from an earlier run), the agent keeps each line. It adds only what is missing.
- **Approval.** In a single run, the agent shows the draft and waits for you. Batch mode does not wait.

## Your files

| File | What it controls | Example |
|---|---|---|
| `destinations.md` | Which title keywords send a meeting to which destination. The first row that matches wins. | [examples/destinations.md](../examples/destinations.md) |
| `people.md` | Who each person is, and how to find them when the transcript says "Speaker 1". | [examples/people.md](../examples/people.md) |
| `conventions/<slug>.md` | For one destination: the page layout, the sections, the style, the Corrections list and what a complete note must have. | [examples/conventions/wendy-site-build.md](../examples/conventions/wendy-site-build.md) |
| `references/<slug>/transcript.md` | Some transcript parts, each with the line that it became. These show the agent how to write. | [examples/references/wendy-site-build/transcript.md](../examples/references/wendy-site-build/transcript.md) |
| `references/<slug>/notes.md` | One finished page that you approved. This is the quality target. | [examples/references/wendy-site-build/notes.md](../examples/references/wendy-site-build/notes.md) |

## Two kinds of destination

| Kind | Page | Sections |
|---|---|---|
| `supervision` | You make the page before the meeting (for example `Tue 24/11/2026`) and write your plans in it. | Discussion Plans (yours), Feedback, Suggested modifications, Next Steps |
| `general` | The agent makes the page. | A summary line, Discussion, Decisions & Suggestions, Next Steps |

## The corrections loop

1. The agent finds a word that looks wrong, for example "gate rod". The word is not in the Corrections list of the destination.
2. It writes `gate rod [?]` in the notes. It adds a row to the Corrections table in Notion, with its guess: "gauge rod".
3. You write the correct word in `Verdict`. Write `correct` to accept the guess.
4. On the next run the agent adds the word to `conventions/<slug>.md`, corrects the old page and deletes the row.

## Good changes to make

- Add the names of your collaborators, methods and software to the Corrections list before the first run.
- After the first approved run, paste the page into `references/<slug>/notes.md`. This makes the biggest improvement to quality.
- Change the Style section if you want less detail or a different wording standard. The default wording standard is ASD-STE100.
