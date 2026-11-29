# Sink: Notion

Needs the Notion connector (tools named `*Notion__notion-*`). `config.json`: `"sink": "notion"` and the `notion` block below. `/setup-shimlab-skills` creates the structure and fills the ids.

```json
"notion": {
  "parent_page": "<Meeting Notes page id>",
  "index_data_source": "collection://<index data source id>",
  "run_log_page": "<Run Log page id>"
}
```

## Structure

```
Meeting Notes (parent_page)
├── Destinations            ← heading; one child page per destination
│   ├── <Destination A>     ← meeting pages live inside, per its conventions file
│   └── Miscellaneous
├── Meeting index           ← database (index_data_source)
├── ## Flags {toggle}       ← to-do list, plus a nested "Cleared flags" toggle
├── ## Corrections {toggle} ← verdict rule bullets, then the corrections table
└── Run Log (run_log_page)  ← newest entry first
```

Index columns: `Title` (title) · `Date` (date) · `Destination` (select, one option per destination) · `Duration` (text) · `Source` (text: `[<meeting id>](<link>)` when the link is a URL, else `<meeting id> · <file name>`) · `Verified` (checkbox, the user's: never set by the skill).

## Notion-flavoured Markdown

Before the first write in a session, read the connector's spec (`notion-fetch` with id `notion://docs/notion-flavored-markdown-spec`) and follow it over anything below.

- Conventions files write a toggle heading as `## Title {toggle="true"}`. That is shorthand: write it in the spec's toggle syntax (at the time of writing `<toggle heading="h2">Title` + blank line + children + `</toggle>`).
- To-do `- [ ] text`. `<page url="…">Title</page>` is a child page (removing the tag deletes the page); `<mention-page url="…"/>` is an inline reference.
- Bare filenames (`skill.md`) get auto-linked as URLs unless backticked.
- Fill sections with `update_content` / `insert_content`; `replace_content` only on pages with no images (their URLs expire). Write all sections of a page in one call, so a failure never leaves it half-written.
- A page the skill creates lands as a `<page>` tag at the **end** of the parent body; when the conventions put it under a heading or inside a column, move the tag there with one `update_content`.

## Writes

- **Source link section** (appended once at the end of each meeting page):
  ```
  ### Source link {toggle="true"}
  	- [<meeting title>](<link>)              ← a local file: its file name, no link
  	- Meeting id: `<id>`
  	- Start: <HHMM> · Duration: <duration>
  	- Written by meeting-notes on <DD/MM/YYYY>
  ```
- **Index upsert**: query the index (rows mode, filter `Source` string_contains the meeting id); update the row if found, else create it under `index_data_source`.
- **Flags / Corrections**: the two toggles on the parent page. Link a flag to the section when Notion exposes its block id; otherwise to the page, naming the section.
- **Run Log**: `insert_content` at position start of `run_log_page`:
  ```
  - DD/MM/YYYY HHMM · scheduled | manual · <model>
  	- Meetings
  		- DD/MM/YYYY · <index title> · [link](<source link>)      ← " · supplemented" on reruns
  	- Skipped                                                    ← omit when empty
  		- DD/MM/YYYY · "<title>" · <reason> · [link](<source link>)
  	- Skill data: <what changed in DATA, or "no changes"> · pushed | not pushed (<why>)
  	- Flags raised: N · Corrections learned: N · Corrections pending: N
  	- Error: <meeting> · <what failed>                           ← only on failure
  ```

## Add a destination

1. Create the destination page under the parent page's **Destinations** heading.
2. Add the select option to `Destination` on the index (`update_data_source` … `ALTER COLUMN "Destination" SET SELECT(...)`, keeping existing options and colours).
3. Write the page id into `notion_page` in `DATA/conventions/<slug>.md`.

## Create the structure (first-time setup)

1. Search for an existing "Meeting Notes" page; reuse it if the user agrees.
2. Otherwise create it (private draft, or under a parent the user names), with the body: a one-line purpose, `## Destinations` (with a `Miscellaneous` child page), the index database, `## Flags {toggle="true"}` (one bullet: "Tick a flag to clear it on the next run."), `## Corrections {toggle="true"}` (bullets: "Fill Verdict with the correct term, or `correct` to accept Claude's guess. The next run learns it." and the empty table), and a `Run Log` child page.
3. Create the index as a database inside the page with the columns above.
4. Write the three ids into `config.json`.
