# Figure work for /slides

Read this when a run meets a sketch, or the user asks for an image edit. Everything here writes only into the deck's `assets/`; images beside the note are never modified.

## What the build already does

`build-deck.py build` trims every image's outer white margin automatically: the crop is the bounding box of all non-white pixels plus a thin pad, so text below or beside a plot (a caption, axis labels, a legend) always stays, and white space inside the image is untouched. Transparent margins count as white; faint grey backgrounds do not. The trimmed copy is WebP lossless, so every kept pixel is identical. Nothing else is altered: no sharpening, upscaling or colour change. Trimming needs no decision and no issue row.

## Edits on the user's instruction

A crop beyond the margin, removing a title or a duplicate legend, matching plot sizes, merging plots into one figure:

1. Work from the original with Pillow, at full resolution. Measure, don't eyeball: find the region with an ink mask (`ImageChops.darker` across the channels, a threshold, `getbbox`), and check the result by viewing it.
2. When plots are merged, bring them to a common content scale by upscaling the smaller with `Image.NEAREST` (smooth upscaling doubles the file and adds colours); never downscale.
3. Save WebP lossless as `<deck folder>/assets/<deck>-edit-NN.webp` (the deck folder is printed by `build`), and set that slide's `images` decision to it (`{"file": "assets/…", "label": "", "alt": "…"}`); a merge that replaces several images is one entry, and the slide's template may change (`figure-pair` → `figure`).
4. Do a run and view the slide.

## Sketches to TikZ

A sketch is `![[drawing.excalidraw]]` or `![[photo.jpg|sketch]]`; the plan lists it under the slide's `sketches`, with `has_tikz` false until a `tikz` block sits directly under it.

1. Read it: `python3 <skill folder>/scripts/build-deck.py sketch <note>` decodes each Excalidraw drawing to its elements (type, position, size, text, arrow bindings, colours); view a `|sketch` photo directly.
2. Draft a clean redraw: the same shapes, connections, labels and relative layout, with straight lines, aligned positions and even spacing. Use `positioning` and named nodes rather than raw coordinates where the layout allows. Text stays LaTeX's Computer Modern, maths as written. Colours: `accent1` first, then `accent2`, `accent3` (all predefined, with `muted`), then any natural colour; `accent3` is light green, so use it as a fill, not for thin lines or text.
3. Compile-test it before offering: write the block into a scratch note beside the deck, or call `compile_tikz` from `build-deck.py`; a block that does not compile is never offered.
4. Offer it as an issue row: Suggested is the full ```` ```tikz ```` block, placed directly under the sketch embed. Each ambiguity in the sketch (an unreadable label, an arrow that could join either of two boxes) is its own row. Applying the row adds a dated `assisted:` entry to the note's frontmatter when the note already has an `assisted:` list.
5. Until the block exists, the sketch and its caption are left out of the deck, and the run reports it.
