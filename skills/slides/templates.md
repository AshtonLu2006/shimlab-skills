---
title: Slide templates
created: 2026-09-30
updated: 2026-09-30
tags: [meta]
---
# Slide templates

The 13 named layouts a deck is built from, and the syntax of the note a deck is built from. Each template is a Marp class in `theme/brain.css`; `scripts/build-deck.py` writes the markup shown under **The templates**, so the skeletons document what a deck contains rather than something to type. `palette.md` holds the tokens and the rules every slide obeys; `autofix.md` lists the syntax slips the skill may correct in a note. Worked examples: `examples/showcase/showcase.md` (every template), `examples/group-meeting/` (a real talk) and `examples/group-meeting-template.md` (a skeleton to copy).

## How a deck is made

The `/slides` skill (`SKILL.md`) runs the loop: tidy the note (only what `autofix.md` allows), decide templates and `[suggested]` text, `build-deck.py plan` → `build` → `check`, then the issues table. Output goes to `<output_dir>/<note-name>/` (default `<root>/outputs/slides/<note-name>/`): `<note-name>.md` (Marp source, slides first, a `build-deck data` block after the last slide), a self-contained `.html`, a `.pdf` with speaker notes, and `assets/` (WebP-lossless copies of the images). `!end` closes the loop.

## Source note syntax

Strict: anything else is a syntax error that `build-deck.py plan` reports with its line number.

| In the note | Becomes |
| --- | --- |
| frontmatter `type: presentation` plus `title` (other keys are kept and ignored) | a presentation note; the `YYYY-MM-DD-` filename prefix is allowed |
| frontmatter `deck-title` | the deck's HTML and PDF title; defaults to the cover heading, then the note's `title` |
| frontmatter `deck-date`, e.g. `2026-10-06` | the cover date, written `6 October 2026`; omitted if absent |
| frontmatter `deck-affiliation`: `none`, `mig` or `unimelb` | the cover byline's affiliation and the end-slide logos (`palette.md`); default `none` |
| frontmatter `deck-byline` | replaces the whole cover byline |
| frontmatter `deck-footer` | Marp `footer:` on every slide |
| anything before the first `##` | ignored: the note's `# Title`, the quick-reference callout |
| `## Heading` | starts a slide; shown as its heading unless a `title:` line follows |
| `# Heading` after the first `##` | a `section` slide |
| `title: Heading` directly under the heading | the shown heading instead, verbatim; the `##` heading is then only a label |
| `title: [suggested]` | a heading written from the slide's content (`palette.md` rule 18) |
| `%% template: name %%` directly under the heading | that template; a modifier may follow the name: `%% template: figure fill %%` |
| `%% template: cover %%`, `%% template: end %%` | the cover and end slides; there are no automatic ones. They take no content: the byline and logos come from the `deck-*` keys |
| `%% skip %%` directly under the heading | slide left out of the deck |
| `![[file.png]]` on its own line | an image, from the note's `Attachments/` (or `attachments/`, or beside the note), else a unique match by name anywhere under the notes root |
| `![[file.png\|a) Ground truth]]` | an image with a sub-figure label (figure-pair); on acknowledgements, a person's name |
| `Figure: caption` on the line after an image, table or code block | its caption, numbered `Figure N.` across the deck |
| `Figure: [suggested]` | a caption written from the slide's content; an image with no `Figure:` line has no caption |
| `![[drawing.excalidraw]]` or `![[photo.jpg\|sketch]]` | a sketch: never shown; the skill redraws it as a `tikz` block placed directly under it (offered as an issue row) |
| a ` ```tikz ` block, optionally after a sketch, then `Figure:` | a figure compiled with tectonic to SVG: Computer Modern text, colours `accent1`, `accent2`, `accent3`, `muted` predefined; a bare `tikzpicture` or a full TikZJax-style document both work |
| `**x**`, `==x==`, `*x*` | bold, accent, italic (rules 7, 26) |
| `$...$`, `$$...$$` | maths |
| `---` with a blank line above it | a divider |
| `### label` | a column label (two-column) |
| `text[^1]` and `[^1]: source` anywhere in the note | a footnote, numbered per slide |
| `> [!note]` callout | speaker notes |
| `[[note]]`, `[[note\|alias]]` in text | plain text: the alias, else the note name |
| `#tag` | dropped |
| other callouts, `![[note]]`, `![[x.pdf]]`, markdown image links | errors: they cannot be shown |

## Selection

When a slide names no template, `build-deck.py plan` proposes the first row that matches (its `auto_template`); the agent may choose differently after viewing the slide's images. A template in the note always wins.

| Content | Template |
|---|---|
| heading is `# ` | `section` |
| heading starts with References | `references` |
| heading starts with Acknowledgements | `acknowledgements` |
| two or three images | `figure-pair` |
| an image and three or more bullets | `figure-side` |
| an image or a `tikz` block | `figure` |
| a table | `table` |
| a code block | `code` |
| a display equation | `equation` |
| exactly two `###` groups | `two-column` |
| anything else | `bullets` |

## Deck file

`build-deck.py build` writes the Marp header (`marp`, `theme: brain`, `paginate`, `math: mathjax`, `lang: en-AU`, `title`, `footer` when set), then the slides separated by `---`, each opening with `<!-- _class: name -->` when it is not `bullets`, speaker notes last in a slide as one HTML comment, footnotes as `<p class="footnotes">`. After the last slide comes the `build-deck data` comment: the source note, its hash, the slide order and each slide's decisions (template, modifiers, `[suggested]` heading and captions, image overrides). It is stripped before rendering; do not hand-edit a generated deck, since the next build replaces it.

## The templates

### cover

The slide marked `%% template: cover %%`, usually first. The three-bar heading divider separates the title from the byline. Its heading is the title (the `##` heading, or its `title:` line); the byline is `deck-byline`, else the author, `deck-date` and the `deck-affiliation` text joined with middle dots. No other content. No slide number.

```markdown
<!-- _class: cover -->
<!-- _paginate: skip -->

# <title>

<hr>

<author-name> · 6 October 2026 · <affiliation text>
```

Limits: title at most three lines.

### section

Starts a part of the talk. One large title. No slide number.

```markdown
<!-- _class: section -->
<!-- _paginate: skip -->

# <section title>
```

### bullets

The default. Heading and bullets up to three levels (rule 30); paragraphs are fine too.

```markdown
## <heading>

- <point>
  - <sub-point>
```

Limits: about 12 lines of body text; heading at most two lines.

### figure

One figure under optional lead text. The figure takes the height left and scales down to fit.

```markdown
<!-- _class: figure -->

## <heading>

- <lead text, optional>

<figure>
<img src="assets/<deck>-fig-NN.png" alt="<what the image shows>">
<figcaption>

**Figure N.** <caption>

</figcaption>
</figure>
```

Limits: lead text at most three lines; caption at most two lines. An image smaller than the space is shown at its own size; the modifier `fill` enlarges it to the space, accepting some softness, only when the user asks. Content after the figure is allowed and follows it. Omit `<figcaption>` for an image the note gives no caption and that is not evidence for a claim (an equation or algorithm shown as a picture).

### figure-pair

Two or three sub-figures sharing one caption, with an optional label each. A label sits above its image, starting at the image's left edge; images scale to the space left. For three, write `<div class="subs three">`.

```markdown
<!-- _class: figure-pair -->

## <heading>

- <lead text, optional>

<figure>
<div class="subs">
<div class="sub">
<p><strong>a) <label></strong></p>
<img src="assets/<deck>-fig-NN.png" alt="<what it shows>">
</div>
<div class="sub">
<p><strong>b) <label></strong></p>
<img src="assets/<deck>-fig-NN.png" alt="<what it shows>">
</div>
</div>
<figcaption>

**Figure N.** (a) <...> compared to (b) <...>

</figcaption>
</figure>
```

Limits: two or three sub-figures; labels one line; caption at most two lines. Label bold is the template's, not added emphasis.

### figure-side

Text on the left, figure on the right; the text is centred vertically.

```markdown
<!-- _class: figure-side -->

## <heading>

<div class="cols">
<div>

- <point>

</div>
<div>

<figure>
<img src="assets/<deck>-fig-NN.png" alt="<what it shows>">
<figcaption>

**Figure N.** <caption>

</figcaption>
</figure>

</div>
</div>
```

Limits: text at most about 10 lines in its column.

### two-column

Two columns of text, each optionally headed by a `###` label or ending in a figure (which then fits its column).

```markdown
<!-- _class: two-column -->

## <heading>

<div class="cols">
<div>

### <left label, optional>

- <point>

</div>
<div>

### <right label, optional>

- <point>

</div>
</div>
```

Limits: about 10 lines per column.

### table

A table in a full grid, with an optional caption. Number columns are right-aligned with `---:`; text columns stay left.

```markdown
<!-- _class: table -->

## <heading>

<figure>

|  | <column> | <number column> |
|---|---|---:|
| <row> | <text> | 12 |

<figcaption>

**Figure N.** <caption>

</figcaption>
</figure>
```

Without a caption, write the table bare, without `<figure>`. Text and a display equation may follow the table. Limits: about 8 rows by 6 columns.

### equation

One or more display equations with optional explanation; a divider may separate two equations.

```markdown
<!-- _class: equation -->

## <heading>

$$
<equation>
$$

- <explanation, optional>
```

Limits: at most three display equations.

### code

A code block in the monospace face with syntax colours, and at most one line of text.

````markdown
<!-- _class: code -->

## <heading>

```python
<code>
```

<one line of text, optional>
````

Limits: about 16 lines of code, 90 characters wide.

For code that must stay on one slide but is longer or wider than that, the modifier `small-code` (on `code`, or `two-column` for two blocks side by side) shrinks the code to 58% and nothing else. It is the one sanctioned shrink, and only on the user's say-so. Two code blocks with one caption after the second get that caption shared under both columns.

### references

A hanging-indent reference list, one paragraph per reference, italics as in the note. Split across slides rather than shrink.

```markdown
<!-- _class: references -->

## References

<Author, A. (Year). Title. *Journal*, volume.>

<Author, B. ...>
```

Limits: about five references per slide.

### acknowledgements

People with their photos, and a stack of logos. In the note a labelled image is a person (the label is the name) and an unlabelled image is a logo. Photos are shown uncropped at one height; logos appear only as the note lists them.

```markdown
<!-- _class: acknowledgements -->

## Acknowledgements

<div class="people">
<div class="person">
<img src="assets/<deck>-fig-NN.png" alt="<name>">
<p><name></p>
</div>
<div class="logo-stack">
<img src="assets/<deck>-fig-NN.png" alt="<organisation>">
</div>
</div>
```

Limits: at most four people.

### end

The slide marked `%% template: end %%`, wherever you put it (an appendix may follow). Its heading follows the usual rule, e.g. `## Questions?`; the contact lines and portrait are fixed, and the logos follow `deck-affiliation`. No other content. No slide number.

```markdown
<!-- _class: end -->
<!-- _paginate: skip -->

# Questions?

<hr>

<div class="end-body">
<div class="contact">
<p><author-name></p>
<p><author-email></p>
</div>
<img class="portrait" src="assets/<deck>-portrait.jpg" alt="<author-name>">
</div>

<div class="logos">
<img src="assets/<deck>-logo-melbourne-integrative-genomics.png" alt="Melbourne Integrative Genomics">
<span class="rule"></span>
<img src="assets/<deck>-logo-university-of-melbourne.svg" alt="The University of Melbourne">
</div>
```

With `mig`, both logos and the rule between them; with `unimelb`, the UniMelb logo alone and no rule; with `none`, no `logos` block.
