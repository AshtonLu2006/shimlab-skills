# AGENTS.md

Instructions for an agent working in this repository (editing the skills, not using them).

## Layout

- `skills/<name>/` holds one skill in the Agent Skills format: `SKILL.md` (agent instructions), `README.md` (human docs), `setup.md` (read by `setup-shimlab-skills`), plus `scripts/`, `templates/`, `examples/`, `docs/` as needed. A skill folder is self-contained; reference its own files by path relative to the folder.
- `.claude-plugin/plugin.json` lists every shipped skill; `.claude-plugin/marketplace.json` makes this repo its own marketplace. Run `claude plugin validate .` after touching either. One warning is expected: the root `CLAUDE.md` is maintainer context, not shipped context.
- `README.md` and `requirements.md` at the root are the human entry points.

## Rules

- **User state never lives in the plugin.** A plugin update replaces `skills/`. Anything a user configures or that grows (config, meeting-notes conventions, people, references) lives under `~/.config/shimlab-skills/<skill>/`. Templates for it live in the skill's `templates/`.
- **Every skill that needs configuration has a `setup.md`** with the sections Explore, Questions, Write, Verify. `setup-shimlab-skills` reads them; it holds no skill-specific logic itself.
- **Human docs** (`README.md` files, `requirements.md`, `docs/`) are written in ASD-STE100 Simplified Technical English: short sentences, one instruction per sentence, active voice, present tense. `SKILL.md` files are written for agents and are exempt.
- **Per-skill README sections**, in order: What it does, When to reach for it, Common questions, It's working if, Customise.
- **Examples use invented data** (the "Bob the Builder" set) except the group-meeting slide deck, which is shared within the Shim Group only. Never add real meeting transcripts, people's details, Notion ids or tokens.
- **Scripts** follow the conventions already in them: diagnostics on stderr as `prog: message`, results on stdout, exit codes 0/1/2/3/130, `--dry-run` before any write, never overwrite a file the script did not create, deletion only to the Trash.
- Add a skill: create `skills/<name>/` with the files above, add it to `plugin.json`'s `skills`, add a row to the root README table, and add its section to `requirements.md`.
