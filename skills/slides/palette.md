---
title: Slide palette
created: 2026-09-29
updated: 2026-10-03
tags: [meta]
color-bg: "#FFFFFF"
color-surface: "#FFFFFF"
color-text: "#1D1D1F"
color-h1: "#1D1D1F"
color-h2: "#1D1D1F"
color-muted: "#6C6C70"
color-border: "#6C6C70"
color-accent-1: "#0088FF"
color-accent-2: "#FF383C"
color-accent-3: "#34C759"
color-divider-faint: "#CCE7FF"
color-divider-deep: "#0066CC"
code-keyword: "#D73A49"
code-function: "#6F42C1"
code-constant: "#005CC5"
code-string: "#032F62"
code-builtin: "#E36209"
code-comment: "#6A737D"
code-tag: "#22863A"
font-sans: IBM Plex Sans
font-mono: IBM Plex Mono
size-h1: 48
size-h2: 28
size-body: 16
size-caption: 12
size-footnote: 12
size-code: 13
size-slide-number: 11
weight-heading: 600
weight-bold: 600
weight-accent: 700
line-divider: 1.25
divider-thickness: 5
divider-gap: 10
divider-share-faint: 75
divider-share-accent: 17
divider-share-deep: 6
affiliation-default: none
affiliation-mig: Melbourne Integrative Genomics, The University of Melbourne
affiliation-unimelb: The University of Melbourne
---
# Slide palette

The single source of truth for the Marp slide theme `brain`. Edit the properties above (Obsidian's Properties panel works), then rebuild:

```sh
python3 scripts/build-slide-theme.py
```

That regenerates `theme/tokens.css` and `theme/brain-fonts.css`. Never edit those two by hand; the script refuses to overwrite a copy it did not write. `theme/brain.css` is the hand-written theme and reads every colour, font, size and weight from the tokens, so it never needs editing to change the palette.

To try a value in one deck without changing the palette, override the token in that deck's frontmatter. It must target `:root`, as the theme does; a `section` selector loses to it:

```yaml
style: |
  :root { --color-accent-1: #1E6EF4; }
```

Hex colours must stay in quotes (`"#0088FF"`): an unquoted `#` starts a YAML comment and the value disappears. The script says so if it happens.

## Colours

No slide shows more than four theme colours. Figures (TikZ figures included), the portrait, logos, code highlighting and the heading divider are exempt.

| Property | Value | Swatch | Job |
|---|---|---|---|
| `color-bg` | `#FFFFFF` | <span style="display:inline-block;width:2.5em;height:1em;background:#FFFFFF;outline:1px solid #6C6C70"></span> | slide background |
| `color-surface` | `#FFFFFF` | <span style="display:inline-block;width:2.5em;height:1em;background:#FFFFFF;outline:1px solid #6C6C70"></span> | reserved for a fill; equal to the background, so nothing is ever shaded |
| `color-text` | `#1D1D1F` | <span style="display:inline-block;width:2.5em;height:1em;background:#1D1D1F"></span> | body text, bullets, links, footnote markers, code. Apple's near-black, 16.8:1 on white |
| `color-h1` | `#1D1D1F` | <span style="display:inline-block;width:2.5em;height:1em;background:#1D1D1F"></span> | cover, section and end-slide titles |
| `color-h2` | `#1D1D1F` | <span style="display:inline-block;width:2.5em;height:1em;background:#1D1D1F"></span> | slide headings |
| `color-muted` | `#6C6C70` | <span style="display:inline-block;width:2.5em;height:1em;background:#6C6C70"></span> | captions, footnotes, footer, slide number, cover byline. Apple systemGray (increased contrast), 5.23:1 on white |
| `color-border` | `#6C6C70` | <span style="display:inline-block;width:2.5em;height:1em;background:#6C6C70"></span> | dividers, table grid lines, the line between end-slide logos |
| `color-accent-1` | `#0088FF` | <span style="display:inline-block;width:2.5em;height:1em;background:#0088FF"></span> | accent 1: `==highlight==` text, always bold, the middle bar of the heading divider; the first colour of a TikZ figure. Apple systemBlue, 3.52:1 on white, which passes only for bold text of 14pt and up; Apple's increased-contrast blue `#1E6EF4` (4.57:1) passes at any size |
| `color-accent-2` | `#FF383C` | <span style="display:inline-block;width:2.5em;height:1em;background:#FF383C"></span> | accent 2, TikZ figures only. Apple systemRed |
| `color-accent-3` | `#34C759` | <span style="display:inline-block;width:2.5em;height:1em;background:#34C759"></span> | accent 3, TikZ figures only. Apple systemGreen, 2.2:1 on white: a fill colour, faint as a thin line or text |
| `color-divider-faint` | `#CCE7FF` | <span style="display:inline-block;width:2.5em;height:1em;background:#CCE7FF"></span> | left bar of the heading divider: accent 1 at 20% on white |
| `color-divider-deep` | `#0066CC` | <span style="display:inline-block;width:2.5em;height:1em;background:#0066CC"></span> | right bar of the heading divider: Apple's web link blue |

### Code colours

Code blocks use GitHub's light syntax colours (highlight.js's `github` style) and are exempt from the four-colour limit, like images. Each property colours a group of highlight.js token classes.

| Property | Value | Swatch | Colours |
|---|---|---|---|
| `code-keyword` | `#D73A49` | <span style="display:inline-block;width:2.5em;height:1em;background:#D73A49"></span> | keywords (`def`, `import`, `return`), types |
| `code-function` | `#6F42C1` | <span style="display:inline-block;width:2.5em;height:1em;background:#6F42C1"></span> | function and class names |
| `code-constant` | `#005CC5` | <span style="display:inline-block;width:2.5em;height:1em;background:#005CC5"></span> | numbers, literals (`True`, `None`), operators, attributes |
| `code-string` | `#032F62` | <span style="display:inline-block;width:2.5em;height:1em;background:#032F62"></span> | strings, docstrings, regular expressions |
| `code-builtin` | `#E36209` | <span style="display:inline-block;width:2.5em;height:1em;background:#E36209"></span> | built-ins (`print`, `len`), symbols |
| `code-comment` | `#6A737D` | <span style="display:inline-block;width:2.5em;height:1em;background:#6A737D"></span> | comments |
| `code-tag` | `#22863A` | <span style="display:inline-block;width:2.5em;height:1em;background:#22863A"></span> | markup tags and CSS selectors |

Everything else in a code block is `color-text`. The build script does not check contrast for these; `code-builtin` is 3.49:1 on white, readable at code size but below the 4.5:1 body-text floor.

## Type

Sizes are points on a 1280 x 720 px slide (960 x 540 pt, the PDF page size); `line-divider` is in px. Weights are CSS weights and need a matching file in `fonts/`.

| Property | Value | Used for |
|---|---|---|
| `font-sans` | IBM Plex Sans | everything except code and maths |
| `font-mono` | IBM Plex Mono | code, commands and file paths only |
| `size-h1` | 48 | cover, section and end-slide titles |
| `size-h2` | 28 | slide headings, one or two lines |
| `size-body` | 16 | body text, table text, cover byline |
| `size-caption` | 12 | figure captions |
| `size-footnote` | 12 | footnotes and footer |
| `size-code` | 13 | code blocks |
| `size-slide-number` | 11 | slide number |
| `weight-heading` | 600 | headings and table header row |
| `weight-bold` | 600 | `**bold**` |
| `weight-accent` | 700 | `==highlight==` |
| `line-divider` | 1.25 | thickness in px of `---` dividers and the line between end-slide logos; table grid lines stay 1px |
| `divider-thickness` | 5 | heading divider bar height (content slides, and under the cover and end-slide title), px |
| `divider-gap` | 10 | gap between the heading divider's bars, px |
| `divider-share-faint`, `divider-share-accent`, `divider-share-deep` | 75, 17, 6 | relative widths of the three heading divider bars |

Maths is set by MathJax in its own Computer Modern face and is not a property.

To change a font, put its `.woff2` files in `fonts/` named `<family-in-kebab-case>-<weight>.woff2` (and `-<weight>-italic.woff2`), set `font-sans` or `font-mono` to the family name, and rebuild. A family with no files there still works on machines that have it installed; the script warns.

## Author and affiliation

Used by the cover and end slide. The author's name, email and optional portrait come from the user config, `~/.config/shimlab-skills/slides/config.json` (keys `author-name`, `author-email`, `portrait`, and optionally `affiliation-default`), never from this file; `/setup-shimlab-skills` writes them. A deck picks an affiliation with `deck-affiliation: mig`; with none set it uses `affiliation-default`.

| Name | Cover byline | End-slide logos |
|---|---|---|
| `none` (default) | <author> · date | none |
| `mig` | <author> · date · Melbourne Integrative Genomics, The University of Melbourne | MIG, UniMelb |
| `unimelb` | <author> · date · The University of Melbourne | UniMelb |

The logos live in `assets/`; the portrait is wherever the config points. Each deck gets its own copies in its `assets/`, so a deck keeps looking the way it did when it was made. With no portrait configured the end slide shows the contact lines alone.

## Rules

The theme's CSS enforces 1 to 14 on every slide. The `/slides` agent obeys 15 to 31 for anything it generates; text and formatting you wrote are kept as written.

Enforced by the theme:

1. No lines or bars attached to headings, and no one-sided borders or stripes, with two exceptions: the heading divider (three bars, faint, accent 1 and deep, across the content width under every content-slide heading) and the same three-bar divider under the cover and end-slide title.
2. No gradients, including gradient text.
3. No shadows or glows.
4. No blur, translucency or glass.
5. No boxes, cards, pills, chips or badges, and no rounded corners. Code blocks are set off by the monospace face and an indent.
6. No colours outside the tokens. At most four theme colours per slide; images, TikZ figures, code highlighting and the heading divider are exempt. Text is Apple's near-black `#1D1D1F`.
7. Accent text is always `weight-accent` and at least `size-body`, and outside code only `==highlight==` is blue. Links are black and underlined.
8. Headings and body text are left-aligned. Figures, captions and display equations are centred; number columns in tables are right-aligned.
9. No all-caps and no wide letter-spacing.
10. The monospace face is for code, commands and file paths only.
11. Lines only as section dividers, in tables, and as the vertical rule between end-slide logos.
12. No animations or slide transitions.
13. Tables are a full grid of 1px `color-border` lines around every cell, with no row shading or filled header. Numbers use tabular figures.
14. Figures are never cropped, stretched, framed, rounded or enlarged past their own resolution, never have text over them, and never go full-bleed.

For the `/slides` agent:

15. No eyebrow or category label above a heading.
16. Never accent part of a heading.
17. Sentence case, never Title Case.
18. A slide's heading is its `title:` line, or its `##` heading when there is none, used as written. Only `title: [suggested]` makes the agent write one: a claim that fits in two lines, never a topic label ("Overview", "Key takeaways", "Next steps").
19. No emoji, sparkles or glyph bullets, and no "→" appended to text. Middle dots are fine.
20. Don't default to threes: bullets, columns and phrases follow the content.
21. Layout follows content. Repeating a layout on consecutive slides is fine.
22. A big-number statistic appears only when the number is in your text.
23. No decorative numbering (01/02/03, numbered circles) unless the order is information.
24. No stock or promotional vocabulary: unlock, seamless, elevate, empower, leverage, robust, game-changing, cutting-edge, delve, crucial, pivotal, landscape, tapestry, showcase, "drive impact".
25. No "It's not X, it's Y" or "not just X but Y", and no em dash used as a punchline.
26. Never add bold, and never write "**Label:** description" bullets. `**bold**` and `==highlight==` appear only where your note has them.
27. The end slide is your name, email, portrait and "Questions?". No thank-you slide, no recap slide, no decorative or stock imagery.
28. Never invent content. Headings, captions and numbers come only from the source text and keep its hedges; citations come only from your `[^n]` footnotes. A footnote marker never directly follows maths, where it reads as an exponent; it goes on the nearest word.
29. On overflow, never shrink text: stop and tell you, with suggested fixes.
30. Bullets go at most three levels deep, and rarely past two.
31. Australian English.

## How to preview in Obsidian

The Marp Slides plugin previews decks with this theme. Its own export buttons often ignore custom themes, so final HTML and PDF come from the command line (next section).

One-time setup:

1. Settings → Community plugins → Marp Slides → gear icon.
2. The plugin reads themes only from inside the vault. Copy this skill's `theme/` folder (three CSS files) into the vault, e.g. to `slides-theme/` (setup offers to do this). Set **Theme Path** to that folder: vault-relative, a folder not a file, no leading or trailing slash.
3. Turn **Enable HTML** on. Figures, columns and the end slide are HTML; with it off they vanish from the preview.
4. Leave **Math Typesettings** on `mathjax` (KaTeX fetches its fonts online) and **MarkdownIt Plugins** off.
5. Settings → Files and links: make sure **New link format** is not "Absolute path in vault", or image paths in decks break.

Previewing a deck:

1. Open `<output_dir>/<deck>/<deck>.md` (default `outputs/slides/<deck>/<deck>.md`).
2. Click the "Show Slide Preview" ribbon icon, or run "Marp Slides: Slide Preview" from the command palette (Cmd+P). The preview opens in a split pane and follows your edits a second after you stop typing.
3. After changing this palette and rebuilding, or editing any file in the theme folder, run "Slide Preview" again: the plugin reads theme files only when the preview opens. If it still looks stale, turn the plugin off and on.

If the preview shows plain default slides or a blank pane: open View → Toggle Developer Tools → Console and look for `CssSyntaxError` or `requires @theme meta`. The theme folder must contain only the three theme CSS files; anything else in that folder, even a stray note, stops the plugin loading them.

## Rendering HTML and PDF

Decks are built by `scripts/build-deck.py`, normally through the `/slides` skill; see `templates.md`. The script strips the `build-deck data` block before rendering (Marp would otherwise show it as a speaker note on the last slide), embeds every image in the HTML so the file stands alone, and writes the PDF with speaker notes as annotations:

```sh
python3 scripts/build-deck.py plan ~/notes/talk.md          # parse and report syntax errors
python3 scripts/build-deck.py build ~/notes/talk.md < decisions.json
python3 scripts/build-deck.py check ~/notes/talk.md --png   # overflow check, slide PNGs
```

Run `marp` by hand only on a stripped copy; on a generated deck it shows the data block as a note.
