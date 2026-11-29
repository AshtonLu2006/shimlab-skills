# getpaper setup

Read by `setup-shimlab-skills`. Writes `~/.config/shimlab-skills/getpaper/config.json`.

## Explore

- `python3 --version` (3.9 or newer). No other dependency.
- An existing config at the path above: show its values as the current answers.
- Obsidian vaults: the registry is `~/Library/Application Support/obsidian/obsidian.json` (macOS), `~/.config/obsidian/obsidian.json` (Linux), `/mnt/c/Users/<name>/AppData/Roaming/obsidian/obsidian.json` (WSL). Each entry has a `path`. Inside the most recently opened vault, look for a folder that already holds papers (`papers/`, `raw/papers/`, `literature/`, `references/`).

## Questions

1. **Destination.** The folder that will hold `<field>/<paper>.md` and `<field>/attachments/<paper>.pdf`. Recommend an existing papers folder in the user's vault; else `<vault>/papers`; else `~/Documents/papers`. Create it on approval.
2. **Embed style.** `wikilink` (`![[paper.pdf]]`, Obsidian) or `markdown` (`![paper.pdf](attachments/paper.pdf)`, every editor). Recommend `wikilink` when a vault was found, `markdown` otherwise.

Skip a question when the existing config already answers it and the user did not ask to change it.

## Write

Read-modify-write: keep every key you do not set.

```json
{
  "schema": 1,
  "dest": "/absolute/path/to/papers",
  "embed": "wikilink"
}
```

Optional keys the user can add later: `tag_overrides` (map a derived tag to another, e.g. `{"computation-and-language": "nlp"}`), `field_map` (map an arXiv category to a folder, e.g. `{"cs.LG": "deep-learning"}`), `pdf_warn_mb` (default 25), `contact` (an email OpenAlex uses for its polite pool).

## Verify

Run `python3 <skill folder>/scripts/import-arxiv.py --print-dest`. It must print the destination and exit 0.
