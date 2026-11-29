---
name: getpaper
description: Import an arXiv paper (by id, URL or title) as a Markdown note plus its PDF into the user's papers folder. Use for /getpaper, or when asked to get, fetch, import, download or save an arXiv paper.
argument-hint: <arxiv id | arxiv url | paper title> [--field NAME]
---

# getpaper

`scripts/import-arxiv.py` sits in this skill's folder (the folder holding this file). Call it `GETPAPER` below: run it as `python3 <skill folder>/scripts/import-arxiv.py`. It needs only `python3` (standard library).

If it exits 2 with `no destination folder`, the user has not run setup. Offer `/setup-shimlab-skills` (it asks where papers go), or ask for a folder and pass `--dest PATH` for this one run.

The script is safe without a terminal: without `--field` it prints its plan, writes nothing and exits 0. That plan is the propose step.

1. Run exactly: `GETPAPER $ARGUMENTS` (the user's words after `/getpaper`).
2. Read the exit code and the first word of stdout:
   - `Imported ...`: the paper was written. Report the note path and the tags, and stop.
   - `Already imported ...`: nothing to do. Say so and stop.
   - `Would import ...`: a plan, nothing written. Show the proposed path, field and tags, and ask whether to proceed. On approval, re-run with the `--field` value the plan named.
   - `Would create ...`: the field folder is new. Show what would be created and ask. On approval, re-run adding `--yes`.
   - exit 2: a refusal or usage error. Report the message verbatim. Do not retry with `--force` or `--update` unless the user asks.
3. A title that matches several papers exits 2 and lists candidates on stderr. Show the list, ask which one, then re-run with that arXiv id.

Never write the note or PDF by other means; the script is the only import path. `GETPAPER --help` documents every flag.
