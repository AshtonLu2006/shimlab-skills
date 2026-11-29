# Source: local transcript file

For any recorder that can export a transcript (Zoom, Teams, Otter, Google Meet, a phone app). No connector needed. `config.json`: `"source": "local-file"` and `"local": {"transcripts_dir": "/absolute/path"}`.

Accepted files: `.txt`, `.md`, `.vtt`, `.srt`. Name them `YYYY-MM-DD HHMM <title>.<ext>` (e.g. `2026-11-24 1000 Bob site build.vtt`) so date, time and title come from the name. Without that pattern, ask the user for the date and title once and suggest renaming.

| Record field | From |
|---|---|
| `id` | `file-` + the first 12 hex characters of the file's sha256 (a renamed file keeps its id; an edited file gets a new one) |
| `title` | the filename after the date and time |
| `start` | the filename's date and time, in `config.timezone` |
| `duration` | `.vtt`/`.srt`: last cue end minus first cue start; otherwise `unknown` |
| `link` | the absolute file path (pages and the index show only the file name) |
| `transcript` | the file text. For `.vtt`/`.srt`, drop cue numbers and timestamps, keep `Speaker: text` lines, and merge consecutive lines from the same speaker |
| `summary` | none (the transcript is the base text) |
| `finalised` | true |
| `modified_at` | the file's modification time |

**Resolve one meeting.** A path → that file. A date fragment or keyword → match filenames in `transcripts_dir`; several matches → list and ask.

**Batch window.** Files in `transcripts_dir` whose filename date (else modification time) falls in the look-back window.

**Another source** (an API or another connector): copy this file to `sources/<name>.md`, fill the same table, and set `"source": "<name>"`. See `docs/source.md`.
