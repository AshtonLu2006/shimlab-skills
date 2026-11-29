# Axis 1: where the transcript comes from

The skill does not read a transcript tool directly. A **source adapter** reads the transcript and gives the skill one **meeting record**. All later steps use only this record. Thus, to use a different recorder, you change only the adapter.

## The meeting record

| Field | Meaning |
|---|---|
| `id` | A unique and stable id for the meeting. |
| `title` | The meeting title. The skill uses it to select the destination. |
| `start` | The start time, in your time zone. |
| `duration` | For example `1h 22 min`, or `unknown`. |
| `link` | A URL or file path back to the source. |
| `transcript` | The full text, with speaker labels. |
| `summary` | The summary from the recorder, if it makes one. |
| `finalised` | `false` while the recorder is still working. |
| `modified_at` | The time of the last change. Batch mode uses it to find meetings that changed. |

## Adapters that are included

| Adapter | Use it when | Set in `config.json` |
|---|---|---|
| [`sources/wispr.md`](../sources/wispr.md) | You record with Wispr Flow and the Wispr Flow connector is connected. | `"source": "wispr"` |
| [`sources/local-file.md`](../sources/local-file.md) | You export transcripts as files (`.vtt`, `.srt`, `.txt`, `.md`). | `"source": "local-file"` and `"local": {"transcripts_dir": "..."}` |

For local files, use this name format: `YYYY-MM-DD HHMM <title>.vtt`. Then the skill gets the date, the time and the title from the name.

## Add an adapter

1. Copy `sources/local-file.md` to `sources/<name>.md`.
2. For each field of the meeting record, write where the value comes from.
3. Write how to find one meeting (by date, keyword or id). Write how to list the meetings in a date range (for batch mode).
4. Write the quirks of the source. For example: no speaker names, merged speakers, or a summary that changes "if" to "will".
5. Set `"source": "<name>"` in `~/.config/shimlab-skills/meeting-notes/config.json`.

The adapter is a set of instructions for the agent. It is not code. A plugin update replaces the files in the skill folder, so keep your adapter in a fork of this repo.

## What changes when the source changes

- **No summary** (for example, local files): the transcript is the base text. The notes take more time and use more tokens, but they are complete.
- **No speaker names**: the skill uses `people.md` to find who is speaking. Write markers for each person, for example "talks about the schedule".
- **Time zone**: convert all times to your time zone in the adapter.
