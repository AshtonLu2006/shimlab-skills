---
name: slides
description: Build a Marp slide deck (self-contained HTML plus PDF) from a Markdown presentation note, then loop on the issues until `!end`. Use for /slides, or when asked to make, build, rebuild or rerun slides or a deck from a note. Not for .pptx files.
argument-hint: <path to presentation note>
---

# /slides <note> … rerun … !end

A **loop** over one `type: presentation` note. Each **run** tidies the note, decides, builds, checks and reports. The user answers by editing the note or instructing you, then says `rerun`. `!end` closes the loop. Until `!end` you may edit that one note, but only the corrections listed in `autofix.md`, plus fixes the user approves by number.

Everything this skill uses sits in its own folder (the folder holding this file), called `SKILL_DIR` below. `BUILD` means `python3 SKILL_DIR/scripts/build-deck.py`.

Before the first run, read `SKILL_DIR/templates.md` (syntax, the 13 templates), `SKILL_DIR/autofix.md` (what you may correct) and rules 15–31 of `SKILL_DIR/palette.md` (everything you write). `figures.md` covers sketches and image edits; read it when a run needs either. `BUILD --help` documents the commands and the decisions JSON. A skeleton note to copy is `SKILL_DIR/examples/group-meeting-template.md`; a finished example is `SKILL_DIR/examples/showcase/`.

If the user has no presentation note yet, offer to copy the skeleton next to their images and fill it in with them.

## A run

1. **Tidy.** `BUILD plan <note>`. For each error, correct the note if `autofix.md` covers it, and nothing else; record each correction for the Tidied list. Repeat `plan` until it exits 0. An error outside `autofix.md` ends the run: report it in the issues table, build nothing.
2. **Decide**, one entry per slide in the plan's order:
   - `template`: the note's `%% template %%` always; otherwise the plan's `auto_template`, unless viewing the slide says otherwise (e.g. a tall image beside heavy text wants `figure-side`).
   - `modifiers`: only ones the user asked for; carry forward the plan's `previous` entry for the slide.
   - `heading` for `title: [suggested]`, `captions` for each `Figure: [suggested]`: a claim from the slide's own text and images, hedges kept, nothing invented (rules 18, 28). Reuse `previous` wording while the slide's content is unchanged.
   - `alt` for every image: what it shows, after viewing it.
   - `images`: only for an edit the user asked for (see `figures.md`).
   - **Sketches** (plan `sketches` with `has_tikz: false`): draft a TikZ redraw and offer it as an issue row, following `figures.md`.
3. **Build.** Pipe the decisions straight in, leaving no file: `BUILD build <note> <<'JSON' … JSON`. It refuses to replace a deck it did not write; pass `--force` only with the user's say-so.
4. **Check.** `BUILD check <note> --png`, then view every slide PNG. Look for overflow (never fix by shrinking text), overlaps, figures too small to read, generated text breaking rules 15–31, a line of the note missing from both slides and speaker notes, and the plan's `duplicate_images`.
5. **Report**, then stop and wait:
   - the output paths (`.md`, `.html`, `.pdf`)
   - **Tidied**: one line per correction made in step 1
   - **Issues**: a table, one row per problem, `# | Slide | Issue | Problem (one line) | Suggested`, or "none". Each **Suggested** cell is one concrete change you can apply exactly as written: the replacement text, the modifier, the image edit. A fix only the user can make (a new screenshot, a re-exported plot) is marked `(yours)`.
   - one closing line: `Reply N - suggested to apply a fix, N - <your fix>, or rerun / !end.`

A run is done when the report is printed; the loop is done only at `!end`.

## Between runs

- **`N - suggested`** (also `1, 3 - suggested`, `all - suggested`): apply those rows' Suggested fixes exactly as written, then do a run. **`N - <text>`**: apply the user's own fix instead. **`N - skip`**: drop the row until the slide changes. A `(yours)` row answered with `suggested` gets a one-line reminder that it needs the user.
- **rerun** (or reinspect): a new run from step 1.
- **An image instruction** (crop, remove a title or legend, match sizes, merge plots): follow `figures.md`, then do a run. Outer white margins are already trimmed by every build.
- **A layout instruction** ("make the code smaller", "make the figure larger"): the matching modifier (`small-code`, `fill`) in that slide's decisions, then a run.
- **Anything touching the user's words** changes only through an issue they approve by number, or their own instruction; otherwise suggest, never edit.

## !end

1. `plan`: if `up_to_date` is true, skip to step 2; otherwise do a full run first.
2. `BUILD unused <note>`: list attachments no note embeds and ask whether to move them to the Trash; only on yes, `BUILD unused <note> --trash --yes`.
3. Print the three output paths. Commit nothing.

## Setup problems

- `marp is not installed`, `Google Chrome not found`, or `No module named 'PIL'`: point the user to `/setup-shimlab-skills`, or to `requirements.md` at the repo root.
- Author name or email blank on the cover or end slide: the user config is unset; `/setup-shimlab-skills` writes it.
- Output landed somewhere unexpected: `BUILD plan <note> -v` prints the notes root and output folder it chose, and where each came from.
