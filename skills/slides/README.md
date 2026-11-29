# slides

Make a slide deck from one Markdown note. The skill writes a self-contained HTML file and a PDF with your speaker notes.

![Showcase deck, all 13 templates](examples/showcase/contact-sheet.png)

## What it does

You write your talk as a normal note. Each `## Heading` starts a slide. Then you type `/slides <note>`. The agent does these steps:

1. It corrects small syntax errors in the note. `autofix.md` lists the only corrections it can make.
2. It selects one of 13 templates for each slide. Examples are `figure`, `figure-pair`, `two-column`, `table`, `equation` and `code`.
3. It builds the deck with `scripts/build-deck.py` and Marp.
4. It makes an image of each slide and examines it for overflow and other problems.
5. It shows you a table of problems. Each row has a suggested fix.

You reply `2 - suggested` to apply fix 2, or `rerun` after you edit the note. Type `!end` when the deck is correct.

The deck goes to `outputs/slides/<note>/`:

| File | Use |
|---|---|
| `<note>.html` | The deck. One file with all images inside. Open it in a browser. |
| `<note>.pdf` | The deck as a PDF, with speaker notes as annotations. |
| `<note>.md` | The Marp source. The skill makes it again on each build. Do not edit it. |
| `assets/` | Copies of your images. The originals do not change. |

## When to reach for it

- Group meetings, progress talks and conference talks.
- You want the deck to look the same as the decks of other people in the group.
- You have slides in a Markdown note and you do not want to arrange boxes in PowerPoint.

Do not use it for `.pptx` files.

## Examples

| Example | What it shows |
|---|---|
| [`examples/showcase/`](examples/showcase/showcase.md) | Every template on one invented topic. Open [`showcase.html`](examples/showcase/outputs/slides/showcase/showcase.html) to see the result. |
| [`examples/group-meeting/`](examples/group-meeting/) | A real Shim Group talk (30 September 2026), with its note, images and HTML. For the group only. |
| [`examples/group-meeting-template.md`](examples/group-meeting-template.md) | A skeleton of a group-meeting talk. Copy it and fill in each `<...>`. |
| [`templates.md`](templates.md) | The note syntax and all 13 templates. |

## Common questions

**Must I use Obsidian?** No. The build reads plain Markdown files. Obsidian is recommended because image embeds (`![[image.png]]`) and comments (`%% ... %%`) are Obsidian syntax. Other editors show these as text, but the build still works. The `requirements.md` file at the repo root has more information.

**Where must my images be?** Put them in an `Attachments/` folder next to the note. The build also finds an image anywhere under your notes root if its name is unique.

**Will the agent change my text?** It changes only the syntax that `autofix.md` lists. It suggests all other changes in the problems table. It applies a suggestion only when you reply with the row number.

**Can I draw a figure by hand?** Yes. Embed a photo of the sketch as `![[sketch.jpg|sketch]]`, or embed an Excalidraw drawing. The agent offers a TikZ version of the sketch. You must have `tectonic` and `poppler` for TikZ.

**Why is my name blank on the cover?** Your name and email come from `~/.config/shimlab-skills/slides/config.json`. Run `/setup-shimlab-skills` to write this file.

## It's working if

- A copy of `examples/showcase/showcase.md` builds 15 slides and the check step reports `No overflow`.
- Your name shows on the cover and on the end slide.
- The HTML file opens in a browser with no other files next to it.

## Customise

| What | Where |
|---|---|
| Your name, email, portrait, default affiliation | `~/.config/shimlab-skills/slides/config.json` (setup writes it; see `examples/slides-config.example.json`) |
| The output folder | `output_dir` in the same config file |
| The notes root, if you do not use Obsidian or git | `root` in the same config file, `$SLIDES_ROOT`, or `--root` |
| Colours, fonts, sizes | `palette.md`, then run `python3 scripts/build-slide-theme.py` |
| The rules for the text that the agent writes | rules 15-31 in `palette.md` |
| What the agent can correct in your note | `autofix.md` |

If you edit files in this skill folder, a plugin update replaces your changes. To keep your changes, fork the repo.
