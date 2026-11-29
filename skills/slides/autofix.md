---
title: Slide note autofix
created: 2026-10-01
updated: 2026-10-01
---
# Slide note autofix

What the `/slides` skill may correct in a presentation note before building, and nothing else. Running `/slides` on a note lets the agent edit that one note until `!end`, limited to this list. Every correction is shown in the run's **Tidied** list.

The rule behind the list: the syntax around your words may be corrected; your words may not. A correction moves or re-marks text, never rewords it.

## In scope

| # | Slip | Corrected to |
|---|---|---|
| 1 | `title: (suggested)`, `title: [Suggested]`, `title:[suggested]` | `title: [suggested]` |
| 2 | `Title: Heading`, `title:Heading` | `title: Heading` |
| 3 | `%%template: x%%`, `%% Template: X %%`, any spacing or case | `%% template: x %%` |
| 4 | a template name that is not one of the 13, e.g. `double figure` | the closest real name, e.g. `two-column`, judged from the name and the slide's content |
| 5 | `%%skip%%`, `%% Skip %%` | `%% skip %%` |
| 6 | `FIgure:`, `figure:`, `Fig:` at the start of a caption line | `Figure:` (the label only; the caption text is untouched) |
| 7 | an image or caption written as a bullet: `- ![[x.png]]`, `- Figure: ...` | the bullet marker removed, the line on its own |
| 8 | a missing blank line before a `---` divider, a table or a list | a blank line added |
| 9 | `[[^1]]` | `[^1]` |
| 10 | a `cite: URL` or `cite this: URL` line on a slide with exactly one footnote marker | `[^1]: URL` (the marker's label, the URL verbatim) |
| 11 | a nested `slides:` frontmatter block with `title`, `date`, `affiliation`, `byline`, `footer` | flat `deck-title`, `deck-date`, `deck-affiliation`, `deck-byline`, `deck-footer` |
| 12 | missing frontmatter `type` or `title` | added (`type: presentation`, `title` from the file name); existing values are kept |
| 13 | a `%% template %%`, `title:` or `%% skip %%` line that is not directly under its slide's `##` heading | moved directly under the heading |

## Out of scope

Reported in the issues table instead, and edited only when the user approves that row (`N - suggested`) or gives the fix themselves:

- spelling, grammar and wording anywhere in your text, headings and captions included
- trailing punctuation in headings (`Takeaway:`), capitalisation, sentence case
- length: splitting a slide, shortening bullets, moving text into speaker notes
- anything unfinished, contradictory or factually doubtful
- a `cite:` line that is ambiguous: no marker, several markers, or no URL
- which image to use, and every image edit beyond trimming outer white margins, which every build does automatically (edits happen only on your instruction, in the deck's `assets/`)
- any file other than the note named in `/slides`
