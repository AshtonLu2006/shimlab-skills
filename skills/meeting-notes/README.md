# meeting-notes

Turn a meeting transcript into structured notes in Notion. The agent sends each meeting to the correct page, keeps an index and learns the names that the transcriber hears wrong.

## What it does

This is the workflow that I use every day:

1. **Wispr Flow** records the meeting. Wispr Flow is an AI meeting note taker. It makes a transcript and a short summary.
2. You type `/meeting-notes 24/11` or ask "file my meeting with Heejung from yesterday". The agent gets the transcript through the Wispr Flow connector.
3. The agent reads the meeting title and selects a **destination**. For example "Heejung FlexiDeconv" or "Shim Lab group meeting". If no destination matches it uses Miscellaneous.
4. The agent writes the notes in the layout of that destination: feedback, suggested changes and next steps. Each line comes from the transcript. The agent does not add facts.
5. It shows you the draft. You approve it or you tell it what to change.
6. It writes the notes into Notion and adds a row to the meeting index.
7. It writes an entry in the **Run Log**. The entry tells you what it filed, what it skipped and what it was not sure of.

Names that the transcriber hears wrong go into a **Corrections** table. You write the correct name in the `Verdict` column. On the next run the agent learns it. Then it corrects that name in all future meetings.

A batch mode does the same for all meetings of the last 8 days with no approval step. You can run it automatically each day. See [Run it automatically](#run-it-automatically-untested).

## What it looks like

The screenshots show an invented "Bob the Builder" setup. The skill made it from the two transcripts in [`examples/transcripts/`](examples/transcripts/).

| | |
|---|---|
| ![Meeting Notes page with destinations, flags and corrections](docs/img/01-parent-page.jpg) **The Meeting Notes page.** It has the destinations, the Flags, the Corrections table with one open question, the Run Log and the index. | ![A destination page with two buckets](docs/img/02-destination-page.jpg) **A destination.** It has individual meetings (pages that you make before the meeting) and group meetings (pages that the agent makes). |
| ![A meeting page, top](docs/img/03-meeting-page-top.jpg) **A meeting page.** "Discussion Plans" is your section. The agent does not change it. The agent fills "Wendy Feedback". | ![A meeting page, bottom](docs/img/04-meeting-page-bottom.jpg) **The same page.** It shows suggested changes, the next steps as to-dos and a link to the source. |
| ![The meeting index](docs/img/05-index.jpg) **The index.** It has one row for each meeting. You tick `Verified` after you check a page. | ![The Run Log](docs/img/06-run-log.jpg) **The Run Log.** It has one entry for each run. The newest entry is at the top. |

## Run it automatically (untested)

I run batch mode every day at 9 am so my notes are ready before work starts. You can do the same. This part is not tested in the plugin yet.

Batch mode files each meeting of the last 8 days that is not in the index yet. It does not wait for your approval. So read the Run Log and the Flags after each run.

| Method | How | Needs |
|---|---|---|
| **Cloud schedule** (works when your computer is off) | In Claude Code type `/schedule` and ask for "every day at 9am run `/shimlab-skills:meeting-notes batch`". | The cloud agent cannot see your `~/.config` folder. Make your settings folder a private git repo. Tell the schedule to install this plugin, clone your settings repo and set `MEETING_NOTES_DATA` to it. Set `"git_push": true` in `config.json` so that new corrections come back to the repo. Connect Notion and Wispr Flow in claude.ai. |
| **Your own computer** (cron or launchd) | Run the command below at 9 am. | Your computer must be on at 9 am. The command must be allowed to use the Notion and Wispr Flow tools. |

```bash
# crontab -e: every day at 09:00
0 9 * * * claude -p "/shimlab-skills:meeting-notes batch" --allowedTools "mcp__claude_ai_Notion" "mcp__claude_ai_Wispr_Flow" "Read" "Edit"
```

If you use local transcript files you do not need the Wispr Flow tools.

## When to reach for it

- You have regular supervision meetings or group meetings and you want notes that you can search.
- You want each meeting in the correct project page with no manual sorting.
- You record meetings with Wispr Flow, Zoom, Teams, Otter or a phone app.

## Common questions

**Must I use Wispr Flow?** No. The skill also reads `.vtt`, `.srt`, `.txt` and `.md` transcript files from a folder. Most recorders can export one of these formats. See [docs/source.md](docs/source.md).

**Must I use Notion?** For now yes. Notion is the only destination that the skill writes. [docs/destination.md](docs/destination.md) tells you how to change it to Obsidian or another tool.

**Does the agent invent things?** No. Each line must come from the transcript or the summary. If the agent is not sure of a name it writes the name as it heard it, adds `[?]` and puts the name in the Corrections table.

**Where are my settings?** They are in `~/.config/shimlab-skills/meeting-notes/`. A plugin update does not change this folder.

**How do I add a new type of meeting?** Type `meeting-notes update`. The agent asks you some questions. Then it makes the destination in your files and in Notion.

## It's working if

- `/meeting-notes <a recent meeting>` shows a draft that has each decision and number from the meeting.
- The page, the index row and the Run Log entry are in Notion after you approve.
- A name that you correct in the Corrections table is correct in the next meeting.

## Customise

You can change the skill on three axes. Each axis has one document.

| Axis | My setup | Change it in | Guide |
|---|---|---|---|
| 1. **Where the transcript comes from** | Wispr Flow connector | `sources/` (add an adapter) and `"source"` in config | [docs/source.md](docs/source.md) |
| 2. **How the notes are written** | Routing by title, grounding, completeness pass, ASD-STE100 wording and the corrections loop | your `conventions/<destination>.md` and `references/<destination>/` | [docs/processing.md](docs/processing.md) |
| 3. **Where the notes go and how they are stored** | Notion: a page for each destination, an index database, Flags, Corrections and a Run Log. The agent selects the destination. | `sinks/` (add a sink) and `"sink"` in config | [docs/destination.md](docs/destination.md) |

To set it up run `/setup-shimlab-skills` and select meeting-notes. To see a complete setup with invented data look in [`examples/`](examples/).
