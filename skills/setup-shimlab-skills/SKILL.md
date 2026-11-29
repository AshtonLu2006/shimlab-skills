---
name: setup-shimlab-skills
description: Configure the ShimLab skills (slides, meeting-notes, getpaper) for this user through a short interview. Run once after installing, and again to change answers.
disable-model-invocation: true
argument-hint: "[slides | meeting-notes | getpaper ...]"
---

# Setup ShimLab skills

Scaffold each user's own configuration for the skills in this plugin. Prompt-driven, not a script: **explore, present what you found, interview, then write**. Nothing is written before the user answers.

The skills are this skill's siblings: `<plugin>/skills/<name>/`, where this file is `<plugin>/skills/setup-shimlab-skills/SKILL.md`. Each has a `setup.md` that lists what to explore, the questions, what to write and how to verify. All user config lives under `~/.config/shimlab-skills/<skill>/`, outside the plugin, so updates never touch it.

## 1. Explore (facts are yours to find, never the user's)

- OS (`uname -s`; WSL if `/proc/version` mentions microsoft), the agent client in use, `python3 --version`.
- Which skills are installed (sibling folders) and which already have config under `~/.config/shimlab-skills/`.
- For each skill to set up, everything its `setup.md` § Explore lists: dependencies, Obsidian vaults, connectors, git identity, existing config.

Run read-only commands only. Do not install, create or write anything in this step.

## 2. Present

One short block: what is installed, what is configured, what is missing (dependencies, connectors), each with the fact you found. Then the first round.

## 3. Interview in grill rounds

Round 0 is always one question unless the user named skills in the arguments:

> ❓ **Q1** - **Which skills to set up?**: slides, meeting-notes, getpaper.
>
> ➡️ <all not yet configured>

Then take the chosen skills' `setup.md` questions and ask them in **rounds**:

- A round holds every question whose prerequisites are already answered (the frontier). Ask the whole frontier at once; a question that depends on an open one waits for a later round.
- Number questions across the whole round (`Q1`, `Q2` …), prefix each with its skill when more than one skill is in play (`getpaper · Destination`).
- Format each exactly:

  ```
  ❓ **Q<n>** - **<title>**: <question, options, the fact it rests on>

  ➡️ <your recommended answer, built from what you explored>
  ```

  Separate questions with `---`. Word each so `yes` accepts the recommendation.
- Skip a question that exploration already settled (say so in one line) or that existing config answers and the user did not ask to change.
- After the round, end with one line: `Reply yes to accept all, or N - <answer> to change one.` Then stop and wait.
- The user's reply settles questions and may raise new ones; recompute the frontier and ask the next round. Done when the frontier is empty.

Rules:

- Never run `sudo`, and never install anything without a `yes` to the question that names the exact command. Print `sudo` lines for the user to run themselves.
- Creating pages in the user's Notion counts as writing: only after the round that proposed it is answered.
- A missing connector is a fact, not a question: tell the user how to connect it and offer to continue with the other skills.

## 4. Write

For each skill, follow its `setup.md` § Write. Config files are JSON with `"schema": 1`; read-modify-write so keys you do not set are kept. Create directories as needed.

## 5. Verify and report

Run each skill's `setup.md` § Verify. Then report:

```
Set up:
  slides         ~/.config/shimlab-skills/slides/config.json - plan of the showcase passed
  getpaper       ~/.config/shimlab-skills/getpaper/config.json - dest /path/to/papers
  meeting-notes  ~/.config/shimlab-skills/meeting-notes/ - Notion: <page link>
Not set up:
  <skill> - <why, and what the user must do>
Try:
  /slides <note>   /getpaper 2006.16236   /meeting-notes <yesterday>
```

Re-running this skill later shows the current answers and changes only what the user asks.
