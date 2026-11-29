# slides setup

Read by `setup-shimlab-skills`. Writes `~/.config/shimlab-skills/slides/config.json`.

## Explore

- Dependencies, each with its install command for this OS:

  | Need | Check | macOS | Linux / WSL |
  |---|---|---|---|
  | python3 + Pillow | `python3 -c "import PIL"` | `brew install pillow` | `python3 -m pip install --user pillow` |
  | marp-cli | `marp --version` | `brew install marp-cli` | `npm install -g @marp-team/marp-cli` |
  | Chrome or Chromium | `/Applications/Google Chrome.app` or `which google-chrome chromium` | install Google Chrome | `sudo apt install chromium` (the user runs it) |
  | TikZ figures (optional) | `which tectonic pdftocairo` | `brew install tectonic poppler` | `sudo apt install poppler-utils` + tectonic from its site |
  | Trash for stale assets (optional) | `which trash trash-put gio` | ships with macOS 15+ | `sudo apt install trash-cli` |

- Git config: `git config user.name`, `git config user.email` (defaults for the author questions).
- Obsidian vaults (registry paths in `getpaper/setup.md`). A vault holds `.obsidian/`; the build finds it on its own as the notes root, so `root` is only needed for a non-Obsidian, non-git notes folder.
- An existing config: show its values as the current answers.

## Questions

1. **Missing dependencies.** One question listing the exact install commands for what is missing. Run them only on `yes`. Never run `sudo`: print those lines for the user to run.
2. **Author name** for the cover byline and end slide. Recommend `git config user.name`.
3. **Author email** for the end slide. Recommend `git config user.email`.
4. **Portrait** for the end slide (a square-ish photo). Optional. Recommend none; the end slide then shows the contact lines alone.
5. **Default affiliation**: `mig` (Melbourne Integrative Genomics + UniMelb logos), `unimelb`, or `none`. A deck overrides it with `deck-affiliation:`. Recommend `mig` for Shim Group members.
6. **Output folder.** Where decks go. Recommend the default, `<notes root>/outputs/slides` (leave `output_dir` unset).
7. **Obsidian preview** (only when a vault was found). Copy `theme/` (three CSS files) into `<vault>/slides-theme/` so the Marp Slides plugin can preview decks, then follow "How to preview in Obsidian" in `palette.md`. Recommend yes. Re-run setup after a plugin update to refresh the copy.

## Write

Read-modify-write: keep every key you do not set. Omit a key the user left unset.

```json
{
  "schema": 1,
  "author-name": "Bob Builder",
  "author-email": "bob@example.org",
  "portrait": "/absolute/path/to/portrait.jpg",
  "affiliation-default": "mig",
  "output_dir": "/absolute/path/to/decks",
  "root": "/absolute/path/to/notes"
}
```

## Verify

Copy `examples/showcase/` to a scratch folder, then run `python3 <skill folder>/scripts/build-deck.py plan <scratch>/showcase.md`. It must exit 0. If marp and Chrome are installed, offer a full test build of the copy.
