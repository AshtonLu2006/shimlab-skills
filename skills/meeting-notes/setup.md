# meeting-notes setup

Read by `setup-shimlab-skills`. Creates `DATA` = `~/.config/shimlab-skills/meeting-notes/` and, on approval, the Notion structure.

## Explore

- `DATA` exists? Read `config.json`, `destinations.md`, `people.md`: show them as the current answers and offer only changes.
- Connectors available in this session: Notion (tools named `*notion-*`), Wispr Flow (`*Wispr_Flow__*`). A missing connector is a fact to report, not a question: say how to connect it (claude.ai → Settings → Connectors, or the client's MCP settings), then re-run setup.
- With Notion: search for an existing page titled "Meeting Notes".
- With Wispr: `list_upcoming_meetings` or `search_meetings` for the last 14 days, to learn the user's real meeting titles (they seed the destination keywords).
- Time zone: `date +%Z` / `/etc/timezone` / `systemsetup -gettimezone`.
- `git config user.name` (default for the user's name).

## Questions

Round 1:

1. **Your name** as it appears in transcripts. Recommend `git config user.name`.
2. **Time zone.** Recommend the detected one.
3. **Transcript source.** `wispr` (connector found) or `local-file` (a folder of exported `.vtt`/`.txt` transcripts). Recommend `wispr` when the connector is connected, else `local-file` with `~/Documents/transcripts`.
4. **Notion home.** Reuse the found "Meeting Notes" page, or create a new private page. Recommend reuse when found, else create.

Round 2 (after round 1):

5. **Destinations.** Propose one row per recurring meeting found in the last 14 days of titles (e.g. "Heejung 1:1 → `Heejung · Individual`, keywords: Heejung, FlexiDeconv"; "Shim Lab group meeting → `Shim Lab · Group`"). Miscellaneous is always last. Recommend the proposal. Each accepted destination is then created exactly as `meeting-notes update` does (SKILL.md, Update mode), but with only the questions this round left open: kind, page title format, pre-created vs created pages.
6. **Batch push.** Leave `batch.git_push` false (recommended). Set it true only if the user will run batch mode from a scheduled cloud routine and wants `DATA` committed to their own private git repo; then also offer `git init` in `DATA`.

## Write

1. Copy `SKILL_DIR/templates/` into `DATA` without overwriting an existing file: `config.json` (from `config.example.json`), `destinations.md`, `people.md`, `conventions/_template.md`, `conventions/miscellaneous.md`, `references/_template/`.
2. Fill `config.json` from the answers.
3. Notion: follow "Create the structure" in `sinks/notion.md`, then write the three ids into `config.json`, and the Miscellaneous page id into `conventions/miscellaneous.md`.
4. Each destination from question 5: Update mode steps 2 and 3.

## Verify

- `config.json` parses, and each Notion id fetches.
- One dry process run: pick the most recent meeting (or a sample file from `SKILL_DIR/examples/transcripts/`), go to step 5 (draft shown in chat), and stop without writing. Ask the user whether the routing and draft look right.
