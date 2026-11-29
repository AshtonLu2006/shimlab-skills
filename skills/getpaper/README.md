# getpaper

Import an arXiv paper into your notes folder. The skill writes one Markdown note and one PDF.

## What it does

You give an arXiv id, an arXiv URL or a paper title. The skill finds the paper and downloads the PDF. Then it writes two files:

```
<dest>/<field>/<surname>-<year>-<title>.md
<dest>/<field>/attachments/<surname>-<year>-<title>.pdf
```

- `<dest>` is your papers folder. You set it during setup.
- `<field>` is the name of the primary arXiv category, for example `machine-learning`.
- The note has YAML frontmatter, the abstract, a source table and an embed of the PDF.

Example frontmatter:

```yaml
type: paper
title: "Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention"
source: "https://arxiv.org/abs/2006.16236v3"
author: "Katharopoulos et al."
date_published: 2020-06-29
date_ingested: 2026-11-29
status: unprocessed
tags: [machine-learning]
```

The script reads metadata from arxiv.org first. If arxiv.org does not reply, it uses export.arxiv.org, then OpenAlex. The script uses the Python standard library only.

## When to reach for it

- You read about a paper and you want it in your notes.
- You remember only part of the title. Use a title search. Add `--relevance` to also search abstracts.
- arXiv has a new version of a paper that you have. Use `--update`.

Type `/getpaper 2006.16236`, or ask in your own words: "get the transformers are RNNs paper".

## Common questions

**Does it overwrite my files?** No. The script writes a marker comment into each note that it makes. It replaces a file only when it finds its own marker, or when you give `--force`.

**What if the paper is already in my notes?** The script finds the paper by its arXiv id, not by its filename. It tells you that the paper is already imported and stops.

**Can I choose the folder for one paper?** Yes. Give `--field NAME`. To send all papers of a category to one folder, add `field_map` to the config.

**Why does it ask before it writes?** The agent shows you the plan first. Nothing changes until you agree.

## It's working if

- `/getpaper 2006.16236` makes one note and one PDF in `<dest>/machine-learning/`.
- The PDF shows inside the note in your editor.
- A second run of the same command says `Already imported`.

## Customise

getpaper has one axis: **the destination**. This is where the note and the PDF go.

You set the destination in one of three ways. The first one that is set wins:

1. The `--dest PATH` flag, for one run.
2. The `$GETPAPER_DEST` environment variable, for one shell.
3. The `"dest"` key in `~/.config/shimlab-skills/getpaper/config.json`, for always.

If none is set, the script stops and tells you what to do.

Other config keys:

| Key | Default | Use |
|---|---|---|
| `embed` | `wikilink` | `wikilink` writes `![[file.pdf]]` (Obsidian). `markdown` writes `![file.pdf](attachments/file.pdf)` (all editors). |
| `field_map` | none | Send an arXiv category to a folder that you choose, for example `{"cs.LG": "deep-learning"}`. |
| `tag_overrides` | none | Change a tag name, for example `{"computation-and-language": "nlp"}`. |
| `pdf_warn_mb` | `25` | Show a warning for PDFs larger than this size. |
| `contact` | none | An email address. OpenAlex gives faster replies to requests that have one. |

The note template is in `render_note()` in `scripts/import-arxiv.py`. Change it there if you want different frontmatter.
