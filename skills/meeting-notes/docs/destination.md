# Axis 3: where the notes go and how they are stored

A **sink** is the place where the skill writes the notes. The included sink is Notion: [`sinks/notion.md`](../sinks/notion.md).

## Ashton's setup (Notion)

```
Meeting Notes
├── Destinations
│   ├── Heejung FlexiDeconv      ← Individual meetings then Shim Lab group meetings
│   ├── <another project>
│   └── Miscellaneous            ← sorted into categories by the agent
├── Meeting index                ← database: Title, Date, Destination, Duration, Source, Verified
├── Flags                        ← things the agent was not sure of
├── Corrections                  ← names the transcriber heard wrong
└── Run Log                      ← one entry for each run
```

The agent selects the destination for each meeting from its title with `destinations.md`. You do not sort meetings by hand. If a meeting looks like it is in the wrong place the agent adds a `routing` flag. You check the flag then tick it. The next run removes it.

The screenshots in the [README](../README.md#what-it-looks-like) show the same structure with invented data.

## Set up Notion

Run `/setup-shimlab-skills` and select meeting-notes. The setup makes the structure above and writes the ids into `config.json`. To make it by hand follow "Create the structure" in `sinks/notion.md`.

## Change the layout

You can change these without a change to the sink:

- **The sections of a page**: the Body section in `conventions/<slug>.md`.
- **Pages that you make before the meeting or pages that the agent makes**: "Found how" in `conventions/<slug>.md`.
- **The categories in Miscellaneous**: `conventions/miscellaneous.md`.
- **The index columns**: change the database in Notion. Then change the column list in a fork of `sinks/notion.md`.

## Change to a different tool (for example Obsidian)

Write a new sink. Copy `sinks/notion.md` to `sinks/<name>.md`. Then replace each part:

| Notion part | Obsidian example |
|---|---|
| Meeting Notes page | a folder such as `Meetings/` |
| a page for each destination | a subfolder for each destination |
| meeting page | `Meetings/<destination>/YYYY-MM-DD <title>.md` |
| Meeting index database | `Meetings/index.md` with a table or the frontmatter of each note with a Dataview query |
| Flags and Corrections | `Meetings/flags.md` and `Meetings/corrections.md` (the same tables) |
| Run Log | `Meetings/run-log.md` with the newest entry at the top |
| Notion-flavoured Markdown | normal Markdown; use `> [!note]-` callouts for toggles |

Set `"sink": "<name>"` in `config.json`. The steps in `SKILL.md` stay the same: write the page, update the index, update Flags and Corrections and write the Run Log.

## Batch runs and git

Batch mode can commit the changes in your settings folder (new corrections and new people) and push them. This is off by default (`"git_push": false`). Turn it on only if a scheduled cloud routine runs batch mode and your settings folder is your own private git repo.
