# Source: Wispr Flow

Needs the Wispr Flow connector (tools named `*Wispr_Flow__*`; in claude.ai, Settings → Connectors). `config.json`: `"source": "wispr"`.

| Record field | From |
|---|---|
| `id` | the meeting id |
| `title` | the meeting title (Wispr returns no attendees, so routing is on the title) |
| `start` | `start_time`, returned in UTC: convert to `config.timezone` |
| `duration` | from the meeting's duration |
| `link` | the meeting's share link |
| `transcript` | `get_meeting` with `view_transcript={}`; follow continuation offsets until the transcript is complete |
| `summary` | the Flow Summary |
| `finalised` | the meeting's finalised status |
| `modified_at` | `modified_at` |

**Resolve one meeting.** A date fragment → `search_meetings` with `since`/`until` covering that local day. A keyword → `search_meetings` with `query`. A share link (`https://notes.wisprflow.ai/shared/...`) → `resolve_share_link`. A meeting id → `get_meeting`.

**Batch window.** `search_meetings` with `since` = now minus the look-back (UTC), paging until `has_more` is false.

**Wispr-specific skips** (in addition to SKILL.md): summary text "No meaningful audio recorded" or "Transcript too short to meaningfully summarize".

**Quirks.** Wispr merges speaker turns and often labels a person "Speaker 1" with no name anywhere: use `people.md` markers. Its summary hardens conditional offers ("if you want, I can...") into commitments: restore them from the transcript.
