# Requirements

This file lists what each skill needs. `/setup-shimlab-skills` finds what is missing on your computer and shows you the install commands. Use this file if you want to install the tools before setup, or if setup fails.

## All skills

| Need | Why | Check |
|---|---|---|
| An agent that reads `SKILL.md` files | Claude Code (recommended), Codex, or another agent | — |
| Python 3.9 or newer | The scripts are Python | `python3 --version` |
| Access to this private repository | To install the skills | open the repository on GitHub |
| macOS, Linux or WSL | The scripts are tested on macOS. Linux and WSL work. Windows without WSL is not tested. | — |

## Recommended editor: Obsidian

The skills are made for [Obsidian](https://obsidian.md). The skills read and write plain Markdown, so you can try VS Code, Typora or a different editor. In those editors some syntax shows as plain text:

| Syntax | Used by | In Obsidian | In other editors |
|---|---|---|---|
| `![[image.png]]` | slides, getpaper | shows the image | shows the text. getpaper can write `![](path)` instead (`"embed": "markdown"`) |
| `%% comment %%` | slides | hidden | shows the text |
| `> [!note]` | slides (speaker notes) | a callout box | a quote |

Obsidian community plugins:

| Plugin | Need | Use |
|---|---|---|
| **Marp Slides** | Optional | Shows a preview of a deck inside Obsidian. The final HTML and PDF come from the slides skill, not from this plugin. Setup can copy the theme into your vault for it. |
| **Excalidraw** | Optional | Draw a sketch. The slides skill can change a sketch into a TikZ figure. |

## slides

| Need | Required | macOS | Linux / WSL |
|---|---|---|---|
| Pillow (Python image library) | Yes | `brew install pillow` | `python3 -m pip install --user pillow` |
| marp-cli | Yes | `brew install marp-cli` | `npm install -g @marp-team/marp-cli` |
| Google Chrome or Chromium | Yes | install Google Chrome | `sudo apt install chromium` |
| tectonic and poppler | Only for TikZ figures | `brew install tectonic poppler` | `sudo apt install poppler-utils`, and tectonic from tectonic-typesetting.github.io |
| A trash command | Only to remove old images | included in macOS 15 and later | `sudo apt install trash-cli` |

If Chrome is in an unusual location, set `CHROME_PATH` to its full path.

## getpaper

Python 3 only. The script uses the standard library. It needs internet access to arxiv.org and api.openalex.org.

## meeting-notes

meeting-notes has no script. The agent does all the work with its connectors.

### Needs

| Need | Required | How to get it |
|---|---|---|
| **Notion connector** | Yes | claude.ai → Settings → Connectors → Notion. In other agents, add the Notion MCP server. |
| **A transcript source** | Yes, one of these | **Wispr Flow connector** (claude.ai → Settings → Connectors → Wispr Flow), **or** a folder of exported transcripts (`.vtt`, `.srt`, `.txt`, `.md`) from Zoom, Teams, Otter or a phone app |
| A Notion workspace where you can make pages | Yes | your personal workspace is sufficient |

### Target structure

Setup makes this structure in your Notion:

```
Meeting Notes
├── Destinations
│   ├── <one page for each type of meeting>
│   └── Miscellaneous
├── Meeting index            ← database: Title, Date, Destination, Duration, Source, Verified
├── Flags                    ← toggle heading: things the agent was not sure of
├── Corrections              ← toggle heading: table of names the transcriber heard wrong
└── Run Log                  ← page: one entry for each run, newest at the top
```

![The Meeting Notes page, made from invented data](skills/meeting-notes/docs/img/01-parent-page.jpg)

The [meeting-notes README](skills/meeting-notes/README.md#what-it-looks-like) has more screenshots.

Your settings go in `~/.config/shimlab-skills/meeting-notes/`:

```
config.json            your name, time zone, source, Notion page ids
destinations.md        which meeting titles go to which destination
people.md              who each person is
conventions/<slug>.md  the layout and style of each destination
references/<slug>/     one approved page for each destination (the quality target)
```

### Start

Run `/setup-shimlab-skills` and select meeting-notes. The agent asks you about your meetings, then makes the structure and the settings.

### If you do not use the setup skill

Give your agent this prompt:

> Read `skills/meeting-notes/setup.md` and `skills/meeting-notes/sinks/notion.md` in the shimlab-skills repository. Make the Notion structure from "Create the structure". Copy `skills/meeting-notes/templates/` to `~/.config/shimlab-skills/meeting-notes/` and fill `config.json` with the new page ids. Then interview me to add one destination for each type of meeting that I have, as `meeting-notes update` describes in `SKILL.md`. Ask before you make or change anything in Notion.
