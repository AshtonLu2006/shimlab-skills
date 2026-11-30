# Shim Lab Skills

Agent skills for the Shim Group. Each skill teaches an AI agent (Claude Code, Codex, or any agent that reads `SKILL.md` files) to do a particular research task.
*Note: This is currently a work in progress and just a few skills that I thought may be helpful out of the box, please let me know via MS Teams if there are any bugs/suggested improvements you have for the skills - always eager to hear about more suggested improvements!*

| Skill | What it does | Type |
|---|---|---|
| [`slides`](skills/slides/README.md) | Makes a slide deck (HTML and PDF) from a Markdown note. 13 templates, a check of each slide, and a fix loop. | `/slides <note>` |
| [`meeting-notes`](skills/meeting-notes/README.md) | Makes structured meeting notes in Notion from a transcript (Wispr Flow, or a transcript file). | `/meeting-notes <meeting>` |
| [`getpaper`](skills/getpaper/README.md) | Imports an arXiv paper into your notes as a Markdown note and a PDF. | `/getpaper <arXiv id or title>` |
| [`setup-shimlab-skills`](skills/setup-shimlab-skills/SKILL.md) | Setup of the GitHub Repo, asks you some questions then configures the other skills. | `/setup-shimlab-skills` |

You can also ask in your own words, for example "make slides from my group meeting note". The agent then selects the correct skill.

## Installation (3 steps)

This repository is private. Before you start, do these steps:

1. Make sure that you can open the repository on GitHub. If you cannot, ask Ashton for an invitation.
2. Give git access to GitHub without a password prompt. Claude Code uses git, and git cannot ask you for a password during an install. Do one of these:
   - Run `gh auth login`, then `gh auth setup-git`.
   - Add an SSH key to your GitHub account and load it in `ssh-agent`.

### 1. Get the skills

Only the Claude Code method is tested. Use one method for each agent. If you use two methods for the same agent, you get each skill two times.

<details>
<summary><strong>Claude Code</strong> (tested)</summary>

In Claude Code, type:

```
/plugin marketplace add AshtonLu2006/shimlab-skills
/plugin install shimlab-skills@shimlab-skills
```

Or, in a terminal:

```bash
claude plugin marketplace add AshtonLu2006/shimlab-skills
claude plugin install shimlab-skills@shimlab-skills
```

To get updates, type `/plugin marketplace update shimlab-skills` in Claude Code.

Automatic updates are off by default. To turn them on, type `/plugin`, open **Marketplaces**, and turn on auto-update for `shimlab-skills`. The automatic update uses the same git access as the install. A `GITHUB_TOKEN` variable alone is not sufficient.

</details>

<details>
<summary><strong>Codex</strong> (untested)</summary>

> [!WARNING]
> This route is not tested yet. Tell Ashton if it works or fails.

```bash
codex plugin marketplace add AshtonLu2006/shimlab-skills
codex plugin add shimlab-skills@shimlab-skills
```

</details>

<details>
<summary><strong>Any other agent</strong> (Cursor, OpenCode, Gemini CLI and others; untested)</summary>

> [!WARNING]
> This route is not tested yet. Tell Ashton if it works or fails.

```bash
npx skills@latest add AshtonLu2006/shimlab-skills
```

When the installer asks which skills to take, include `setup-shimlab-skills`. To update, run `npx skills@latest update`.

</details>

<details>
<summary><strong>Manual copy</strong> (no installer; untested)</summary>

> [!WARNING]
> This route is not tested yet. Tell Ashton if it works or fails.

```bash
git clone git@github.com:AshtonLu2006/shimlab-skills.git
cp -R shimlab-skills/skills/* ~/.claude/skills/     # Claude Code
cp -R shimlab-skills/skills/* ~/.agents/skills/     # most other agents
```

To update, run `git pull` and copy again.

</details>

### 2. Run `/setup-shimlab-skills`

The agent first examines your computer: your operating system, the tools that are installed, your Obsidian vaults and your connectors. Then it asks you a small number of questions. Each question has a recommended answer. Reply `yes` to accept all answers, or `2 - <your answer>` to change answer 2. Then the agent writes your settings in `~/.config/shimlab-skills/`.

For example, the agent asks these questions:

- getpaper: "Save papers to `~/Vaults/research/papers`?"
- slides: "Use your name and email on the cover slide?"
- meeting-notes: "Make the Meeting Notes page in your Notion?"

### 3. Use the skills

```
/slides ~/Vaults/research/notes/group-meeting.md
/getpaper 2006.16236
/meeting-notes yesterday
```

## Requirements

Each skill needs different tools. [requirements.md](requirements.md) lists them, and tells you how to install them. The setup skill also finds what is missing and gives you the commands.

These skills are made for **Obsidian**. The skills read and write plain Markdown files, so other editors also work. But some syntax (`![[image.png]]` embeds, `%% comments %%`) shows correctly only in Obsidian.

## Your settings and updates

- The plugin files are in the plugin folder. An update replaces them.
- Your settings are in `~/.config/shimlab-skills/<skill>/`. An update does not change them.
- If you change a skill (for example, the slide theme or a meeting-notes source), fork this repository and install from your fork.

## For maintainers

[AGENTS.md](AGENTS.md) has the rules for changes to this repository. After a change to a manifest, run `claude plugin validate .`. The warning about `CLAUDE.md` is expected.
