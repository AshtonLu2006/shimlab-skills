#!/usr/bin/env python3
"""build-deck - build a Marp slide deck from a presentation note.

The deterministic half of the /slides skill (the folder above scripts/). The agent does
the judgement half: it tidies the note, picks templates, writes [suggested] headings
and captions, and reviews the result. The two talk over stdin and stdout, so no plan
file is ever written:

  plan NOTE     parse the note and print it as JSON: slides, their contents, the
                automatic template, resolved images, syntax errors, and the decisions
                recorded by the previous build
  build NOTE    read the agent's decisions (JSON) on stdin and write the deck
  check NOTE    measure every rendered slide for overflow; optionally export PNGs
  unused NOTE   list, or move to the Trash, attachments beside the note that no note
                under the notes root embeds

A deck lives in <output_dir>/<note-name>/ (default <root>/outputs/slides): the Marp source <note-name>.md, a
self-contained .html (images embedded), a .pdf with speaker notes, and assets/ with
WebP-lossless copies of the images. The Marp source ends with a `build-deck data`
comment holding the decisions, so re-runs reuse them; it is stripped before
rendering, because Marp would otherwise show it as a speaker note.

Syntax: templates.md. Theme and rules: palette.md. Both sit in the skill folder.
Needs marp-cli (brew install marp-cli), Google Chrome, and Pillow (brew install pillow).

Usage: python3 scripts/build-deck.py {plan,build,check,unused} NOTE [options]
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

__version__ = "1.0.0"
APP = "build-deck"
MARKER = "build-deck data"

# Two roots. SKILL_DIR is this skill's own folder (theme, palette, fonts, logos), read-only.
# VAULT is the user's notes root (image search, outputs); main() sets it per note, see
# resolve_root(). The name VAULT is kept because every image lookup hangs off it.
SKILL_DIR = Path(__file__).resolve().parent.parent
THEME_DIR = SKILL_DIR / "theme"
PALETTE = SKILL_DIR / "palette.md"
META_ASSETS = SKILL_DIR / "assets"
CONFIG_DIR = Path(os.environ.get("SLIDES_CONFIG_DIR")
                  or (Path.home() / ".config" / "shimlab-skills" / "slides"))
CONFIG_JSON = CONFIG_DIR / "config.json"
VAULT = Path.cwd()
SLIDES_OUT = VAULT / "outputs" / "slides"


def find_chrome():
    """$CHROME_PATH, then the macOS app, then a Chrome or Chromium on PATH (Linux, WSL)."""
    env = os.environ.get("CHROME_PATH")
    if env:
        return env
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if Path(mac).exists():
        return mac
    for exe in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(exe)
        if found:
            return found
    return mac


CHROME = find_chrome()

TEMPLATES = ("cover", "section", "bullets", "figure", "figure-pair", "figure-side",
             "two-column", "table", "equation", "code", "references",
             "acknowledgements", "end")
MODIFIERS = {"fill": ("figure",), "small-code": ("code", "two-column")}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp"}
TECTONIC = shutil.which("tectonic")
TIKZ_SCALE = 1.6           # 16pt slide body / 10pt LaTeX text
# TikZ figures: compiled with tectonic in this standalone wrapper, then converted to SVG.
# Text stays Computer Modern; the palette's accents are available by name.
TIKZ_PREAMBLE = r"""\documentclass[tikz,border=4pt]{standalone}
\usepackage{amsmath,amssymb}
\usetikzlibrary{arrows.meta,positioning,shapes.geometric,shapes.misc,calc,fit,backgrounds,decorations.pathreplacing}
"""
LOSSLESS_SOURCES = {".png", ".bmp", ".gif"}
MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".gif": "image/gif"}
SKIP_DIRS = {".git", ".obsidian", ".trash", "node_modules", ".venv"}
LOGOS = {"mig": ("logo-melbourne-integrative-genomics.png", "Melbourne Integrative Genomics"),
         "unimelb": ("logo-university-of-melbourne.svg", "The University of Melbourne")}
AFFILIATION_LOGOS = {"mig": ("mig", "unimelb"), "unimelb": ("unimelb",), "none": ()}

_QUIET = False
_VERBOSE = False
_STDOUT_USED = False


class UserError(Exception):
    def __init__(self, message, code=2, details=()):
        super().__init__(message)
        self.code = code
        self.details = list(details)


# --------------------------------------------------------------------------- output

def diag(msg):
    print(f"{APP}: {msg}", file=sys.stderr)


def vdiag(msg):
    if _VERBOSE:
        diag(msg)


def warn(msg):
    print(f"{APP}: warning: {msg}", file=sys.stderr)


def result(summary, *details):
    global _STDOUT_USED
    if _QUIET:
        return
    if _STDOUT_USED:
        print()
    print(summary)
    for d in details:
        if d:
            print(f"  {d}")
    _STDOUT_USED = True


def data(text):
    """Machine-readable output (1.4): bare, never suppressed by --quiet."""
    global _STDOUT_USED
    print(text)
    _STDOUT_USED = True


def plural(n, singular, plural_form=None):
    return f"{n} {singular}" if n == 1 else f"{n} {plural_form or singular + 's'}"


def human_bytes(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def rel(path: Path):
    try:
        return path.resolve().relative_to(VAULT).as_posix()
    except ValueError:
        return str(path)


# ------------------------------------------------------------------------ atomic io

def atomic_write(path: Path, payload: bytes):
    tmp = path.with_name(f".{path.name}.{APP}-{os.getpid()}.tmp")
    try:
        with open(tmp, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def trash_command():
    """A recoverable delete (4.3), never rm: macOS trash, trash-cli, or gio."""
    for exe, pre in (("trash", []), ("trash-put", []), ("gio", ["trash"])):
        found = shutil.which(exe)
        if found:
            return [found, *pre]
    return None


def trash(paths, required=True):
    cmd = trash_command()
    if not cmd:
        msg = ("no trash command found (macOS 15 ships trash; on Linux install "
               "trash-cli or use gio)")
        if required:
            raise UserError(msg, 2)
        warn(f"{msg}; left {plural(len(paths), 'stale file')} in place")
        return False
    subprocess.run([*cmd, *[str(p) for p in paths]], check=True,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    return True


# ---------------------------------------------------------------------- frontmatter

def split_frontmatter(text):
    """(frontmatter lines, body lines, body start line number)."""
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[1:i], lines[i + 1:], i + 2
    return [], lines, 1


def flat_fields(fm_lines):
    """Flat `key: value` pairs; also reports nested keys, which the Properties panel
    cannot edit and the deck syntax does not use."""
    fields, nested = {}, []
    for n, line in enumerate(fm_lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = re.split(r"(?:^|\s+)#", value.strip(), maxsplit=1)[0].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key.strip()] = value
        nxt = fm_lines[n + 1] if n + 1 < len(fm_lines) else ""
        if value == "" and nxt.startswith(("  ", "\t")) and not nxt.strip().startswith("- "):
            nested.append(key.strip())
    return fields, nested


def user_config():
    if not CONFIG_JSON.exists():
        return {}
    try:
        cfg = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError) as exc:
        warn(f"could not read {CONFIG_JSON}: {exc}; using defaults")
        return {}


USER_KEYS = ("author-name", "author-email", "affiliation-default", "portrait")


def palette_fields():
    try:
        fm, _, _ = split_frontmatter(PALETTE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise UserError(f"palette not found: {PALETTE}")
    fields = flat_fields(fm)[0]
    # Author details belong to the person building the deck, never to the palette's
    # author: they come only from the user config, and are blank when it is unset.
    for key in USER_KEYS:
        fields.pop(key, None)
    cfg = user_config()
    for key in USER_KEYS:
        if cfg.get(key):
            fields[key] = str(cfg[key])
    return fields


# --------------------------------------------------------------------------- inline

INLINE_PROTECT = re.compile(r"(`[^`]*`|\$\$.+?\$\$|\$[^$\n]+?\$)")
WIKILINK = re.compile(r"(?<!!)\[\[([^\]|#]*)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]")
TAG = re.compile(r"(?<![\w&#/`])#[A-Za-z][\w/-]*")
MARKER_RE = re.compile(r"\[\^([^\]\s]+)\](?!:)")


def inline(text, footnote_order):
    """Wikilinks to text, ==x== to <mark>, tags dropped, footnote markers numbered in
    order of first use on the slide. Code spans and maths are left alone."""
    out = []
    for i, part in enumerate(INLINE_PROTECT.split(text)):
        if i % 2:
            out.append(part)
            continue
        part = WIKILINK.sub(lambda m: (m.group(2) or Path(m.group(1)).name).strip(), part)
        part = re.sub(r"==(.+?)==", r"<mark>\1</mark>", part)
        part = TAG.sub("", part)

        def mark(m):
            key = m.group(1)
            if key not in footnote_order:
                footnote_order.append(key)
            return f"<sup>{footnote_order.index(key) + 1}</sup>"
        part = MARKER_RE.sub(mark, part)
        out.append(part)
    return "".join(out)


# ------------------------------------------------------------------------- parsing

TEMPLATE_LOOSE = re.compile(r"^\s*%%\s*template\s*:\s*(.*?)\s*%%\s*$", re.I)
TEMPLATE_STRICT = re.compile(r"^%% template: (\S.*?) %%$")
TITLE_LOOSE = re.compile(r"^\s*title\s*:", re.I)
TITLE_STRICT = re.compile(r"^title: (\S.*)$")
FIGURE_LOOSE = re.compile(r"^\s*(?:[-*+]\s+)?fig(?:ure)?\s*:", re.I)
FIGURE_STRICT = re.compile(r"^Figure: (\S.*)$")
EMBED = re.compile(r"!\[\[([^\]|]+?)(?:\|([^\]]*))?\]\]")
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([\w+-]*)")
FOOTDEF = re.compile(r"^\[\^([^\]\s]+)\]:\s?(.*)$")
SUGGESTED = "[suggested]"


class Slide:
    def __init__(self, label, line, level):
        self.label = label
        self.line = line
        self.level = level          # 1 = section, 2 = slide
        self.title = None           # explicit title:, or SUGGESTED
        self.template = None        # from %% template: %%
        self.modifiers = []
        self.skip = False
        self.blocks = []            # (kind, payload, line)
        self.notes = []


def parse_note(note: Path):
    text = note.read_text(encoding="utf-8")
    fm, body, start = split_frontmatter(text)
    fields, nested = flat_fields(fm)
    errors = []
    for key in nested:
        errors.append((1, f"nested frontmatter `{key}:` - write flat keys such as deck-title, deck-date, deck-affiliation"))
    footdefs = {}
    slides = []
    cur = None
    started = False
    in_fence = None
    fence_lines = []
    in_comment = False
    i = 0
    # expand every leading tab to two spaces, keeping list nesting
    lines = [re.sub(r"^(\t+)", lambda m: "  " * len(m.group(1)), ln) for ln in body]

    def lineno(k):
        return start + k

    para = []

    def flush_para():
        nonlocal para
        if para and cur is not None:
            cur.blocks.append(("text", "\n".join(t for t, _ in para), para[0][1]))
        para = []

    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        n = lineno(i)
        # fenced code
        if in_fence is not None:
            if s.startswith(in_fence[0]) and set(s) <= set(in_fence[0][0]) and len(s) >= len(in_fence[0]):
                if cur is not None and in_fence[1].lower() == "tikz":
                    cur.blocks.append(("tikz", fence_lines, in_fence[2]))
                elif cur is not None:
                    cur.blocks.append(("code", {"lang": in_fence[1], "lines": fence_lines}, in_fence[2]))
                in_fence = None
            else:
                fence_lines.append(raw)
            i += 1
            continue
        # Obsidian comments spanning lines
        if in_comment:
            if "%%" in s:
                in_comment = False
            i += 1
            continue
        heading = re.match(r"^(#{1,2}) (.+?)\s*$", raw)
        if heading and (started or heading.group(1) == "##"):
            flush_para()
            started = True
            cur = Slide(heading.group(2).strip(), n, len(heading.group(1)))
            slides.append(cur)
            i += 1
            # directives directly under the heading
            while i < len(lines):
                d = lines[i].strip()
                if not d:
                    i += 1
                    continue
                if TEMPLATE_LOOSE.match(d):
                    m = TEMPLATE_STRICT.match(d)
                    if not m:
                        errors.append((lineno(i), f"malformed template line `{d}` - write `%% template: name %%`"))
                    words = (m.group(1) if m else TEMPLATE_LOOSE.match(d).group(1)).split()
                    if words and " ".join(words).lower() == SUGGESTED:
                        pass
                    elif words:
                        name, mods = words[0], words[1:]
                        full = " ".join(words)
                        if full in TEMPLATES:
                            name, mods = full, []
                        if name not in TEMPLATES:
                            errors.append((lineno(i), f"unknown template `{full}` - one of: {', '.join(TEMPLATES)}"))
                            mods = []
                        cur.template = name if name in TEMPLATES else None
                        for mod in mods:
                            if mod not in MODIFIERS:
                                errors.append((lineno(i), f"unknown modifier `{mod}` - one of: {', '.join(MODIFIERS)}"))
                            elif cur.template and cur.template not in MODIFIERS[mod]:
                                errors.append((lineno(i), f"modifier `{mod}` applies only to {', '.join(MODIFIERS[mod])}"))
                            else:
                                cur.modifiers.append(mod)
                    i += 1
                    continue
                if d == "%% skip %%" or re.match(r"^%%\s*skip\s*%%$", d, re.I):
                    if d != "%% skip %%":
                        errors.append((lineno(i), f"malformed skip line `{d}` - write `%% skip %%`"))
                    cur.skip = True
                    i += 1
                    continue
                if TITLE_LOOSE.match(d):
                    m = TITLE_STRICT.match(d)
                    if not m:
                        errors.append((lineno(i), f"malformed title line `{d}` - write `title: Heading` or `title: [suggested]`"))
                        value = d.split(":", 1)[1].strip()
                    else:
                        value = m.group(1)
                    if re.fullmatch(r"[\[(]\s*suggested\s*[\])]", value, re.I):
                        if value != SUGGESTED:
                            errors.append((lineno(i), f"write `title: {SUGGESTED}`"))
                        value = SUGGESTED
                    cur.title = value
                    i += 1
                    continue
                break
            continue
        if not started:
            i += 1          # everything before the first ## is ignored: note title, quick reference
            continue
        # comments
        if s.startswith("%%"):
            flush_para()
            if s.count("%%") == 1:
                in_comment = True
            elif TEMPLATE_LOOSE.match(s) or TITLE_LOOSE.match(s):
                errors.append((n, "template and title lines go directly under the slide's ## heading"))
            i += 1
            continue
        raw = re.sub(r"%%.*?%%", "", raw)
        s = raw.strip()
        if not s:
            flush_para()
            i += 1
            continue
        fm_ = FENCE.match(raw)
        if fm_:
            flush_para()
            in_fence = (fm_.group(2), fm_.group(3), n)
            fence_lines = []
            i += 1
            continue
        fd = FOOTDEF.match(s)
        if fd:
            flush_para()
            footdefs[fd.group(1)] = (fd.group(2).strip(), n)
            i += 1
            continue
        if re.match(r"^\[\[\^[^\]]+\]\]", s) or "[[^" in s:
            errors.append((n, "`[[^1]]` is a wikilink - write the footnote marker as `[^1]`"))
        if s.startswith("$$"):
            flush_para()
            block = [raw]
            if not (s.endswith("$$") and len(s) > 2 and s != "$$"):
                i += 1
                while i < len(lines) and not lines[i].strip().endswith("$$"):
                    block.append(lines[i])
                    i += 1
                if i < len(lines):
                    block.append(lines[i])
            cur.blocks.append(("math", "\n".join(block), n))
            i += 1
            continue
        if s.startswith("|"):
            flush_para()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cur.blocks.append(("table", rows, n))
            continue
        if s.startswith(">"):
            flush_para()
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            head = re.match(r"^\[!(\w+)\][+-]?\s*(.*)$", quote[0].strip())
            if head and head.group(1).lower() == "note":
                body_ = ([head.group(2)] if head.group(2) else []) + quote[1:]
                cur.notes.append("\n".join(body_).strip())
            elif head:
                errors.append((n, f"`[!{head.group(1)}]` callouts cannot be shown - only `> [!note]` (speaker notes)"))
            else:
                cur.blocks.append(("text", "\n".join("> " + q for q in quote), n))
            continue
        if re.fullmatch(r"-{3,}", s):
            if para:
                errors.append((n, "`---` directly under text makes it a heading - leave a blank line above the divider"))
                para = []
            else:
                cur.blocks.append(("divider", None, n))
            i += 1
            continue
        if s.startswith("### "):
            flush_para()
            cur.blocks.append(("h3", s[4:].strip(), n))
            i += 1
            continue
        if re.match(r"^!\[[^\[]", s) or re.search(r"!\[[^\]]*\]\([^)]+\)", s):
            errors.append((n, "markdown image links are not supported - embed with `![[file.png]]`"))
        emb = EMBED.fullmatch(s)
        if emb:
            flush_para()
            ename, elabel = emb.group(1).strip(), (emb.group(2) or "").strip()
            if is_sketch(ename, elabel):
                cur.blocks.append(("sketch", {"name": ename, "label": elabel}, n))
            else:
                cur.blocks.append(("image", {"name": ename, "label": elabel}, n))
            i += 1
            continue
        if EMBED.search(s):
            if re.match(r"^[-*+]\s+!\[\[", s):
                errors.append((n, "image written as a bullet - put `![[...]]` on its own line"))
            else:
                errors.append((n, "an image embed must be on its own line"))
        if FIGURE_LOOSE.match(s):
            flush_para()
            m = FIGURE_STRICT.match(s)
            if not m:
                errors.append((n, f"malformed caption `{s[:40]}` - write `Figure: caption` on its own line"))
                cap = s.split(":", 1)[1].strip()
            else:
                cap = m.group(1)
            cur.blocks.append(("caption", SUGGESTED if cap.lower() == SUGGESTED else cap, n))
            i += 1
            continue
        if re.match(r"^\s*[-*+]?\s*cite(?: this)?\s*:", s, re.I):
            errors.append((n, f"`{s[:40]}` - write the source as a footnote definition `[^1]: source`"))
        para.append((raw, n))
        i += 1
    flush_para()
    if in_fence is not None:
        errors.append((in_fence[2], "code block is never closed"))
    if not slides:
        errors.append((1, "no slides - each slide starts with a `## Heading`"))
    return fields, slides, footdefs, errors


# ------------------------------------------------------------------------- images

def vault_files():
    for root, dirs, files in os.walk(VAULT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield Path(root) / f


def resolve_image(name, note: Path, index):
    """Obsidian's lookup for a bare embed name: the note's own attachment folders first,
    then a unique match anywhere in the vault."""
    for folder in (note.parent / "Attachments", note.parent / "attachments", note.parent):
        p = folder / name
        if p.is_file():
            return p, None
    if "/" in name:
        p = VAULT / name
        if p.is_file():
            return p, None
    hits = index.get(Path(name).name, [])
    if len(hits) == 1:
        return hits[0], None
    if not hits:
        return None, f"image not found: {name}"
    return None, f"ambiguous image name {name}: {', '.join(rel(h) for h in hits)}"


def image_size(path: Path):
    if path.suffix.lower() == ".svg":
        return None
    try:
        from PIL import Image
        with Image.open(path) as im:
            return list(im.size)
    except Exception:
        return None


# ------------------------------------------------------------------------ analysis

def units_of(slide):
    """Group blocks: images (consecutive), tables and code blocks take the caption that
    follows them. Returns items: ('unit', dict) or (kind, payload)."""
    items, errors = [], []
    for kind, payload, line in slide.blocks:
        if kind == "caption":
            prev = items[-1] if items else None
            if prev and prev[0] == "unit" and prev[1]["caption"] is None:
                prev[1]["caption"] = payload
                prev[1]["caption_line"] = line
            elif prev and prev[0] == "sketch" and prev[1]["caption"] is None:
                prev[1]["caption"] = payload
            else:
                errors.append((line, "a `Figure:` caption must follow an image, table or code block"))
            continue
        if kind == "image":
            prev = items[-1] if items else None
            if prev and prev[0] == "unit" and prev[1]["kind"] == "images" and prev[1]["caption"] is None:
                prev[1]["images"].append(dict(payload, line=line))
                continue
            items.append(("unit", {"kind": "images", "images": [dict(payload, line=line)], "caption": None, "line": line}))
            continue
        if kind in ("table", "code", "tikz"):
            prev = items[-1] if items else None
            if kind == "tikz" and prev and prev[0] == "sketch" and prev[1]["caption"] is None:
                prev[1]["tikz"] = True
            items.append(("unit", {"kind": kind, "payload": payload, "caption": None, "line": line}))
            continue
        if kind == "sketch":
            items.append(("sketch", dict(payload, line=line, tikz=False, caption=None), line))
            continue
        items.append((kind, payload, line))
    return items, errors


def bullets_in(slide):
    return sum(len(re.findall(r"^\s*(?:[-*+]|\d+[.)])\s", p, re.M)) for k, p, _ in slide.blocks if k == "text")


def auto_template(slide, items):
    if slide.level == 1:
        return "section"
    if slide.template:
        return slide.template
    low = slide.label.lower()
    if low.startswith("references"):
        return "references"
    if low.startswith("acknowledgements"):
        return "acknowledgements"
    units = [p for k, p, *_ in items if k == "unit"]
    image_units = [u for u in units if u["kind"] == "images"]
    n_images = sum(len(u["images"]) for u in image_units) + sum(1 for u in units if u["kind"] == "tikz")
    if len(image_units) == 1 and 2 <= n_images <= 3:
        return "figure-pair"
    if n_images == 1:
        return "figure-side" if bullets_in(slide) >= 3 else "figure"
    if len(units) == 2 and all(u["kind"] in ("images", "table", "code", "tikz") for u in units) and n_images != 1:
        return "two-column"
    if any(u["kind"] == "table" for u in units):
        return "table"
    if any(u["kind"] == "code" for u in units):
        return "code"
    if any(k == "math" for k, *_ in items):
        return "equation"
    if sum(1 for k, *_ in items if k == "h3") == 2:
        return "two-column"
    return "bullets"


# ------------------------------------------------------------------------- deck io

def deck_paths(note: Path):
    name = note.stem
    folder = SLIDES_OUT / name
    return name, folder, folder / f"{name}.md"


DATA_RE = re.compile(r"\n*<!--\n" + re.escape(MARKER) + r"[^\n]*\n(.*?)\n-->\s*$", re.S)


def read_data_block(deck_md: Path):
    if not deck_md.exists():
        return None, False
    text = deck_md.read_text(encoding="utf-8")
    m = DATA_RE.search(text)
    if not m:
        return None, True
    try:
        return json.loads(m.group(1)), True
    except json.JSONDecodeError:
        return None, True


def strip_data_block(text):
    return DATA_RE.sub("\n", text)


# ----------------------------------------------------------------------------- plan

def make_plan(note: Path):
    note = note.resolve()
    if not note.is_file():
        raise UserError(f"note not found: {note}")
    fields, slides, footdefs, errors = parse_note(note)
    index = {}
    for f in vault_files():
        if f.suffix.lower() in IMAGE_EXT:
            index.setdefault(f.name, []).append(f)
    name, folder, deck_md = deck_paths(note)
    previous, exists = read_data_block(deck_md)
    sha = hashlib.sha256(note.read_bytes()).hexdigest()
    out_slides = []
    for idx, s in enumerate(slides, 1):
        items, uerr = units_of(s)
        errors += uerr
        imgs = []
        for kind, *rest in items:
            if kind != "unit" or rest[0]["kind"] != "images":
                continue
            for im in rest[0]["images"]:
                path, err = resolve_image(im["name"], note, index)
                if err:
                    errors.append((im["line"], err))
                elif path.suffix.lower() not in IMAGE_EXT:
                    errors.append((im["line"], f"`![[{im['name']}]]` is not an image - note embeds, PDFs and drawings cannot be shown"))
                imgs.append({"name": im["name"], "label": im["label"], "path": rel(path) if path else None,
                             "size": image_size(path) if path else None, "line": im["line"]})
        sketches = []
        for kind, *rest in items:
            if kind != "sketch":
                continue
            sk = rest[0]
            path = resolve_sketch(sk["name"], note, index)
            if path is None:
                errors.append((sk["line"], f"sketch not found: {sk['name']}"))
            sketches.append({"name": sk["name"], "path": rel(path) if path else None,
                             "kind": "excalidraw" if path and path.name.endswith(".excalidraw.md") else "image",
                             "has_tikz": sk["tikz"], "caption": sk["caption"], "line": sk["line"]})
        if s.level == 2 and s.template in ("cover", "end") and any(k not in ("divider",) for k, *_ in items):
            errors.append((s.line, f"the {s.template} slide takes no content - its byline and logos come from the deck-* frontmatter"))
        texts = [s.label, s.title or ""]
        for kind, payload, _ in s.blocks:
            if kind in ("text", "caption", "h3"):
                texts.append(payload)
            elif kind == "table":
                texts.append("\n".join(payload))
        for key in dict.fromkeys(m for tx in texts for m in MARKER_RE.findall(tx)):
            if key not in footdefs:
                errors.append((s.line, f"footnote [^{key}] has no definition `[^{key}]: source`"))
        captions = [p["caption"] for k, p, *_ in items if k == "unit" and p["caption"] is not None]
        out_slides.append({
            "index": idx, "label": s.label, "line": s.line, "section": s.level == 1,
            "title": s.title, "template": s.template, "modifiers": s.modifiers, "skip": s.skip,
            "auto_template": auto_template(s, items),
            "images": imgs,
            "sketches": sketches,
            "tikz_blocks": sum(1 for k, *_ in s.blocks if k == "tikz"),
            "captions": captions,
            "suggested_captions": sum(1 for c in captions if c == SUGGESTED),
            "text": "\n\n".join(p for k, p, _ in s.blocks if k in ("text", "math")),
            "tables": sum(1 for k, *_ in s.blocks if k == "table"),
            "code_blocks": sum(1 for k, *_ in s.blocks if k == "code"),
            "notes": s.notes,
        })
    deck_fields = {k: v for k, v in fields.items() if k.startswith("deck-") and v}
    if "deck-affiliation" in deck_fields and deck_fields["deck-affiliation"] not in AFFILIATION_LOGOS:
        errors.append((1, f"deck-affiliation must be one of: {', '.join(AFFILIATION_LOGOS)}"))
    if "deck-date" in deck_fields and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", deck_fields["deck-date"]):
        errors.append((1, "deck-date must be YYYY-MM-DD"))
    outputs = [folder / f"{name}.{e}" for e in ("md", "html", "pdf")]
    by_hash = {}
    for s in out_slides:
        for im in s["images"]:
            if im["path"]:
                h = hashlib.sha256((VAULT / im["path"]).read_bytes()).hexdigest()
                by_hash.setdefault(h, []).append(f"slide {s['index']}: {im['name']}")
    duplicates = [v for v in by_hash.values() if len(set(x.split(": ", 1)[1] for x in v)) > 1]
    return {
        "note": rel(note), "deck": name, "deck_dir": rel(folder), "type": fields.get("type"),
        "deck_fields": deck_fields, "source_sha256": sha,
        "up_to_date": bool(previous and previous.get("source-sha256") == sha and all(p.exists() for p in outputs)),
        "deck_md_is_generated": previous is not None or not exists,
        "previous": (previous or {}).get("slides", {}),
        "errors": [{"line": ln, "message": msg} for ln, msg in sorted(errors)],
        "duplicate_images": duplicates,
        "slides": out_slides,
    }, (fields, slides, footdefs)


# ---------------------------------------------------------------------------- build

# Whitespace trimming: a pixel is blank when it is transparent or every channel is at
# least WHITE_FLOOR, which tolerates JPEG noise around white but keeps faint grey
# backgrounds. Only the outer margin goes: the crop is the bounding box of every
# non-blank pixel, so a caption or label below a plot stays, and so does any white space
# inside the image. TRIM_PAD keeps a thin white margin so nothing touches the edge.
WHITE_FLOOR = 245
TRIM_PAD = 0.015
_TRIM_CACHE = {}


def trim_box(src: Path):
    """(left, top, right, bottom) to crop to, or None when there is no margin to trim."""
    key = str(src)
    if key in _TRIM_CACHE:
        return _TRIM_CACHE[key]
    box = None
    if src.suffix.lower() not in (".svg", ".gif"):
        from PIL import Image, ImageChops
        with Image.open(src) as im:
            rgba = im.convert("RGBA")
        white = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        white.alpha_composite(rgba)
        r, g, b, _ = white.split()
        darkest = ImageChops.darker(ImageChops.darker(r, g), b)
        ink = darkest.point(lambda v: 255 if v < WHITE_FLOOR else 0)
        bbox = ink.getbbox()
        if bbox:
            w, h = rgba.size
            pad = max(8, round(TRIM_PAD * min(w, h)))
            l, t, r_, b_ = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                            min(w, bbox[2] + pad), min(h, bbox[3] + pad))
            if (l, t, r_, b_) != (0, 0, w, h):
                box = (l, t, r_, b_)
    _TRIM_CACHE[key] = box
    return box


def asset_name(deck, n, src: Path):
    lossless = src.suffix.lower() in LOSSLESS_SOURCES or trim_box(src) is not None
    ext = ".webp" if lossless else src.suffix.lower()
    return f"{deck}-fig-{n:02d}{ext}"


def make_asset(src: Path, dst: Path, dry):
    """The image with its outer white margin trimmed (trim_box), saved WebP lossless so
    every kept pixel is identical; an untrimmed image from a lossy source is copied as
    is. Kept when already newer than its source."""
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime and dst.stat().st_size > 0:
        return "unchanged"
    if dry:
        return "write"
    box = trim_box(src)
    if dst.suffix == ".webp" and (box or src.suffix.lower() != ".webp"):
        from PIL import Image
        tmp = dst.with_name(f".{dst.name}.tmp.webp")
        try:
            with Image.open(src) as im:
                out = im.crop(box) if box else im
                out.save(tmp, "WEBP", lossless=True, quality=100, method=4, exact=True)
            os.replace(tmp, dst)
        finally:
            if tmp.exists():
                tmp.unlink()
    else:
        atomic_write(dst, src.read_bytes())
    return "trimmed" if box else "write"


def fmt_date(value):
    d = dt.date.fromisoformat(value)
    return f"{d.day} {d.strftime('%B %Y')}"


def figcaption(n, text):
    return f"<figcaption>\n\n**Figure {n}.** {text}\n\n</figcaption>\n"


def build(note: Path, decisions, args):
    plan, (fields, slides, footdefs) = make_plan(note)
    if plan["errors"]:
        raise UserError(f"{rel(note)} has {plural(len(plan['errors']), 'syntax error')}",
                        details=[f"line {e['line']}: {e['message']}" for e in plan["errors"]])
    note = note.resolve()
    name, folder, deck_md = deck_paths(note)
    if not plan["deck_md_is_generated"] and not args.force:
        raise UserError(f"refusing to overwrite {deck_md}: it has no `{MARKER}` block, so {APP} did not write it. "
                        "Pass --force to replace it.")
    dec_slides = decisions.get("slides", [])
    if len(dec_slides) != len(slides):
        raise UserError(f"decisions list {len(dec_slides)} slides, the note has {len(slides)}")
    pal = palette_fields()
    problems = []
    index = {}
    for f in vault_files():
        if f.suffix.lower() in IMAGE_EXT:
            index.setdefault(f.name, []).append(f)
    assets_dir = folder / "assets"
    wanted = {}            # asset filename -> source path
    by_source = {}
    fig_n = 0
    img_n = 0
    parts = []
    record = {}
    order = []
    deck_title = fields.get("deck-title")

    tikz_wanted = {}       # asset filename -> full LaTeX source

    def tikz_asset(lines, line):
        """Compiled here, cached by a hash of the full LaTeX source."""
        src = tikz_source(lines)
        fname = f"{name}-tikz-{hashlib.sha256(src.encode()).hexdigest()[:10]}.svg"
        tikz_wanted[fname] = (src, line)
        dst = assets_dir / fname
        if not dst.exists() and not args.dry_run:
            assets_dir.mkdir(parents=True, exist_ok=True)
            compile_tikz(src, dst, line)
        return f"assets/{fname}"

    def asset_for(src: Path):
        nonlocal img_n
        key = str(src.resolve())
        if key not in by_source:
            img_n += 1
            fname = asset_name(name, img_n, src)
            by_source[key] = fname
            wanted[fname] = src
        return f"assets/{by_source[key]}"

    for s, d, p in zip(slides, dec_slides, plan["slides"]):
        if d.get("label") != s.label:
            raise UserError(f"decision {p['index']} is for `{d.get('label')}`, the note's slide {p['index']} is `{s.label}`")
        if s.skip:
            continue
        template = "section" if s.level == 1 else (d.get("template") or p["auto_template"])
        if s.template and template != s.template:
            problems.append(f"slide {p['index']} ({s.label}): the note asks for `{s.template}`, decisions say `{template}`")
            continue
        if template not in TEMPLATES:
            problems.append(f"slide {p['index']} ({s.label}): unknown template `{template}`")
            continue
        mods = list(dict.fromkeys(s.modifiers + list(d.get("modifiers") or [])))
        for m in mods:
            if m not in MODIFIERS or template not in MODIFIERS[m]:
                problems.append(f"slide {p['index']} ({s.label}): modifier `{m}` does not apply to `{template}`")
        if s.title == SUGGESTED:
            heading = d.get("heading")
            if not heading:
                problems.append(f"slide {p['index']} ({s.label}): `title: [suggested]` needs a heading in the decisions")
                continue
        else:
            heading = s.title or s.label
        items, _ = units_of(s)
        overrides = d.get("images")
        caps = iter(d.get("captions") or [])
        alt = d.get("alt") or {}
        footnote_order = []
        heading_md = inline(heading, footnote_order)
        rec = {"template": template, "modifiers": mods}
        if s.title == SUGGESTED:
            rec["heading"] = heading
        rec_caps = []

        def caption_text(c):
            if c == SUGGESTED:
                t = next(caps, None)
                if not t:
                    problems.append(f"slide {p['index']} ({s.label}): `Figure: [suggested]` needs a caption in the decisions")
                    t = ""
                rec_caps.append(t)
                return t
            return c

        def img_tag(im, cls=""):
            src = im.get("file")
            if src:
                path = (folder / src)
                if not path.is_file():
                    problems.append(f"slide {p['index']} ({s.label}): image override {src} not found")
                href = src
                label = im.get("label", "")
            else:
                path, err = resolve_image(im["name"], note, index)
                href = asset_for(path)
                label = im.get("label", "")
            a = (im.get("alt") or alt.get(im.get("name") or src or "") or label or "").replace('"', "&quot;")
            c = f' class="{cls}"' if cls else ""
            return f'<img{c} src="{href}" alt="{a}">', label

        def emit_unit(u):
            nonlocal fig_n
            cap = ""
            if u["caption"] is not None:
                fig_n += 1
                cap = figcaption(fig_n, inline(caption_text(u["caption"]), footnote_order))
            if u["kind"] == "images":
                imgs = u["images"]
                if overrides is not None:
                    imgs = overrides
                if len(imgs) == 1:
                    tag, _ = img_tag(imgs[0])
                    return f"<figure>\n{tag}\n{cap}</figure>"
                subs = []
                for im in imgs:
                    tag, label = img_tag(im)
                    lab = f"<p><strong>{inline(label, footnote_order)}</strong></p>\n" if label else ""
                    subs.append(f'<div class="sub">\n{lab}{tag}\n</div>')
                three = " three" if len(imgs) == 3 else ""
                return f'<figure>\n<div class="subs{three}">\n' + "\n".join(subs) + f"\n</div>\n{cap}</figure>"
            if u["kind"] == "tikz":
                href = tikz_asset(u["payload"], u["line"])
                text_alt = (u["caption"] if u["caption"] not in (None, SUGGESTED) else "Diagram").replace('"', "&quot;")
                return f'<figure>\n<img src="{href}" alt="{text_alt}">\n{cap}</figure>'
            if u["kind"] == "table":
                table = table_md(u["payload"], footnote_order)
                return f"<figure>\n\n{table}\n\n{cap}</figure>" if cap else table
            code = code_md(u["payload"])
            return f"<figure>\n\n{code}\n\n{cap}</figure>" if cap else code

        def emit_item(it):
            kind = it[0]
            if kind == "unit":
                return emit_unit(it[1])
            if kind == "sketch":
                return ""          # a reference for the TikZ block, never shown
            if kind == "text":
                return inline(it[1], footnote_order)
            if kind == "math":
                return it[1]
            if kind == "divider":
                return "<hr>"
            if kind == "h3":
                return f"### {inline(it[1], footnote_order)}"
            return ""

        units = [it for it in items if it[0] == "unit"]
        body = []
        if template == "section":
            body.append(f"# {heading_md}")
        elif template == "cover":
            by = fields.get("deck-byline")
            if not by:
                aff = fields.get("deck-affiliation") or pal.get("affiliation-default", "none")
                bits = [pal.get("author-name", "")]
                if fields.get("deck-date"):
                    bits.append(fmt_date(fields["deck-date"]))
                if aff != "none":
                    bits.append(pal.get(f"affiliation-{aff}", ""))
                by = " · ".join(b for b in bits if b)
            body.append(f"# {heading_md}\n\n<hr>\n\n{by}")
            deck_title = deck_title or heading
        elif template == "end":
            aff = fields.get("deck-affiliation") or pal.get("affiliation-default", "none")
            portrait_src = Path(pal["portrait"]).expanduser() if pal.get("portrait") else None
            if portrait_src and not portrait_src.is_file():
                warn(f"portrait not found, leaving it out: {portrait_src}")
                portrait_src = None
            portrait_tag = ""
            if portrait_src:
                portrait_tag = (f"<img class=\"portrait\" src=\"{asset_for(portrait_src)}\" "
                                f"alt=\"{pal.get('author-name', '')}\">\n")
            block = (f"# {heading_md}\n\n<hr>\n\n<div class=\"end-body\">\n<div class=\"contact\">\n"
                     f"<p>{pal.get('author-name', '')}</p>\n<p>{pal.get('author-email', '')}</p>\n</div>\n"
                     f"{portrait_tag}</div>")
            logos = AFFILIATION_LOGOS.get(aff, ())
            if logos:
                tags = []
                for k in logos:
                    fname, altt = LOGOS[k]
                    tags.append(f'<img src="{asset_for(META_ASSETS / fname)}" alt="{altt}">')
                block += "\n\n<div class=\"logos\">\n" + "\n<span class=\"rule\"></span>\n".join(tags) + "\n</div>"
            body.append(block)
        elif template == "acknowledgements":
            imgs = [im for u in units if u[1]["kind"] == "images" for im in u[1]["images"]]
            people = [im for im in imgs if im["label"]]
            logos = [im for im in imgs if not im["label"]]
            html = ['<div class="people">']
            for im in people:
                tag, label = img_tag(im)
                html.append(f'<div class="person">\n{tag}\n<p>{inline(label, footnote_order)}</p>\n</div>')
            if logos:
                html.append('<div class="logo-stack">\n' + "\n".join(img_tag(im)[0] for im in logos) + "\n</div>")
            html.append("</div>")
            body.append(f"## {heading_md}\n\n" + "\n".join(html))
        elif template == "figure-side":
            fig = [it for it in items if it[0] == "unit" and it[1]["kind"] == "images"]
            if len(fig) != 1:
                problems.append(f"slide {p['index']} ({s.label}): figure-side needs exactly one image")
                continue
            left = "\n\n".join(emit_item(it) for it in items if it is not fig[0])
            body.append(f"## {heading_md}\n\n<div class=\"cols\">\n<div>\n\n{left}\n\n</div>\n<div>\n\n{emit_item(fig[0])}\n\n</div>\n</div>")
        elif template == "two-column":
            h3 = [k for k, it in enumerate(items) if it[0] == "h3"]
            if len(h3) == 2:
                cols = [items[:h3[1]], items[h3[1]:]]
                shared = None
            elif len(units) == 2:
                split = items.index(units[0]) + 1
                cols = [items[:split], items[split:]]
                shared = None
                u1, u2 = units[0][1], units[1][1]
                if u1["caption"] is None and u2["caption"] is not None and u2["kind"] == u1["kind"]:
                    shared, u2["caption"] = u2["caption"], None
            else:
                problems.append(f"slide {p['index']} ({s.label}): two-column needs two `###` groups or two images, tables or code blocks")
                continue
            inner = [("\n\n".join(emit_item(it) for it in c)) for c in cols]
            grid = f"<div class=\"cols\">\n<div>\n\n{inner[0]}\n\n</div>\n<div>\n\n{inner[1]}\n\n</div>\n</div>"
            if shared is not None:
                fig_n += 1
                grid = f"<figure>\n{grid}\n{figcaption(fig_n, inline(caption_text(shared), footnote_order))}</figure>"
            body.append(f"## {heading_md}\n\n{grid}")
        else:
            if template == "figure" and (len(overrides) > 1 if overrides is not None
                                         else any(len(u[1].get("images", [])) > 1 for u in units)):
                problems.append(f"slide {p['index']} ({s.label}): figure takes one image - use figure-pair for two or three")
                continue
            if template == "figure-pair":
                ims = [u for u in units if u[1]["kind"] == "images"]
                n_im = len(overrides) if overrides is not None else sum(len(u[1]["images"]) for u in ims)
                if len(ims) != 1 or not (1 <= n_im <= 3) or (overrides is None and n_im < 2):
                    problems.append(f"slide {p['index']} ({s.label}): figure-pair takes two or three images in one group")
                    continue
            content = "\n\n".join(emit_item(it) for it in items)
            body.append(f"## {heading_md}\n\n{content}" if content.strip() else f"## {heading_md}")
        if footnote_order:
            missing = [k for k in footnote_order if k not in footdefs]
            if missing:
                problems.append(f"slide {p['index']} ({s.label}): undefined footnotes {', '.join(missing)}")
            else:
                fn = " · ".join(f"<sup>{i + 1}</sup> {inline(footdefs[k][0], [])}" for i, k in enumerate(footnote_order))
                body.append(f'<p class="footnotes">{fn}</p>')
        if s.notes:
            body.append("<!--\n" + "\n\n".join(n.replace("-->", "->") for n in s.notes) + "\n-->")
        directives = []
        classes = " ".join([template] + mods)
        if template != "bullets" or mods:
            directives.append(f"<!-- _class: {classes} -->")
        if template in ("cover", "end", "section"):
            directives.append("<!-- _paginate: skip -->")
        parts.append(("\n".join(directives) + "\n\n" if directives else "") + "\n\n".join(body))
        if rec_caps:
            rec["captions"] = rec_caps
        if d.get("alt"):
            rec["alt"] = d["alt"]
        if overrides is not None:
            rec["images"] = overrides
        record[s.label] = rec
        order.append(s.label)
    if problems:
        raise UserError(f"cannot build {name}: {plural(len(problems), 'problem')}", details=problems)

    header = ["---", "marp: true", "theme: brain", "paginate: true", "math: mathjax", "lang: en-AU",
              f"title: {json.dumps(deck_title or fields.get('title') or name, ensure_ascii=False)}"]
    if fields.get("deck-footer"):
        header.append(f"footer: {json.dumps(fields['deck-footer'], ensure_ascii=False)}")
    header.append("---")
    data_block = {"generated-by": f"{APP} {__version__}", "source": rel(note),
                  "source-sha256": plan["source_sha256"], "order": order, "slides": record}
    deck_text = ("\n".join(header) + "\n\n" + "\n\n---\n\n".join(parts) + "\n\n<!--\n" + MARKER
                 + " (for the /slides skill; removed before rendering)\n"
                 + json.dumps(data_block, indent=2, ensure_ascii=False) + "\n-->\n")

    # assets
    existing = sorted(p.name for p in assets_dir.iterdir()) if assets_dir.is_dir() else []
    stale = [f for f in existing if f not in wanted and f not in tikz_wanted
             and "-edit-" not in f and not f.startswith(".")]
    if args.dry_run:
        writes = sum(1 for f, src in wanted.items() if make_asset(src, assets_dir / f, True) == "write")
        result(f"Would build {folder}/",
               f"{plural(len(order), 'slide')}, {plural(fig_n, 'numbered figure')}",
               f"{name}.md, {name}.html, {name}.pdf",
               f"assets: {writes} to write, {len(wanted) - writes} unchanged, {len(stale)} stale to move to the Trash")
        return 0
    assets_dir.mkdir(parents=True, exist_ok=True)
    counts = {"write": 0, "trimmed": 0, "unchanged": 0}
    for fname, src in wanted.items():
        counts[make_asset(src, assets_dir / fname, False)] += 1
        vdiag(f"asset {fname} <- {rel(src)}")
    if stale:
        trash([assets_dir / f for f in stale], required=False)
    atomic_write(deck_md, deck_text.encode("utf-8"))
    html, pdf = render(folder, name, deck_text)
    result(f"Built {folder}/",
           f"{plural(len(order), 'slide')}, {plural(fig_n, 'numbered figure')}",
           f"{name}.md, {name}.html ({human_bytes(html)}), {name}.pdf ({human_bytes(pdf)})",
           f"assets: {counts['write'] + counts['trimmed']} written ({counts['trimmed']} with white margins trimmed), "
           f"{counts['unchanged']} unchanged"
           + (f", {len(stale)} stale moved to the Trash" if stale else ""))
    return 0


def table_md(rows, footnote_order):
    """Right-align number columns the note left unaligned."""
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    if len(cells) < 2 or not all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells[1]):
        return "\n".join(inline(r, footnote_order) for r in rows)
    sep = cells[1]
    body = cells[2:]
    out_sep = []
    for j, spec in enumerate(sep):
        spec = spec.replace(" ", "")
        if ":" in spec:
            out_sep.append(spec)
            continue
        col = [r[j] if j < len(r) else "" for r in body]
        vals = [re.sub(r"[*_]", "", c).strip() for c in col]
        placeholder = lambda v: v in ("", "…", "...", "?", "-", "–") or v.startswith("—")
        numeric = [v for v in vals if not placeholder(v)]
        is_num = numeric and all(re.match(r"^[-+]?[\d.]", v) for v in numeric)
        out_sep.append("---:" if is_num and j > 0 else "---")
    lines = ["| " + " | ".join(inline(c, footnote_order) for c in cells[0]) + " |",
             "|" + "|".join(out_sep) + "|"]
    lines += ["| " + " | ".join(inline(c, footnote_order) for c in r) + " |" for r in body]
    return "\n".join(lines)


def code_md(code):
    lines = code["lines"]
    indents = [len(l) - len(l.lstrip()) for l in lines if l.strip()]
    cut = min(indents) if indents else 0
    return f"```{code['lang']}\n" + "\n".join(l[cut:] for l in lines) + "\n```"


# ------------------------------------------------------------------- tikz, sketches

def is_sketch(name, label):
    return name.endswith((".excalidraw", ".excalidraw.md")) or label.lower() == "sketch"


def resolve_sketch(name, note: Path, index):
    """An Excalidraw embed names `X.excalidraw`; the file is `X.excalidraw.md`."""
    if name.endswith(".excalidraw") or name.endswith(".excalidraw.md"):
        target = name if name.endswith(".md") else name + ".md"
        hits = [f for f in vault_files() if f.name == Path(target).name]
        return hits[0] if len(hits) == 1 else None
    path, err = resolve_image(name, note, index)
    return path


def tikz_source(lines):
    """A block may be a bare tikzpicture or a whole TikZJax-style document; either way it
    is compiled inside TIKZ_PREAMBLE, with the palette's colours defined."""
    body = "\n".join(lines)
    pal = palette_fields()
    colours = "".join(f"\\definecolor{{{n}}}{{HTML}}{{{pal[k].lstrip('#')}}}\n"
                      for n, k in (("accent1", "color-accent-1"), ("accent2", "color-accent-2"),
                                   ("accent3", "color-accent-3"), ("muted", "color-muted"))
                      if k in pal)
    if "\\begin{document}" in body:
        pre, rest = body.split("\\begin{document}", 1)
        pre = "\n".join(l for l in pre.splitlines() if not l.strip().startswith("\\documentclass"))
        doc = rest.split("\\end{document}", 1)[0]
    else:
        pre, doc = "", body
    return TIKZ_PREAMBLE + colours + pre + "\n\\begin{document}\n" + doc.strip() + "\n\\end{document}\n"


def compile_tikz(src, dst: Path, line):
    if not TECTONIC:
        raise UserError("tectonic is not installed - run: brew install tectonic")
    cairo = shutil.which("pdftocairo")
    if not cairo:
        raise UserError("pdftocairo is not installed - run: brew install poppler")
    with tempfile.TemporaryDirectory(prefix=f"{APP}-tikz-") as tmp:
        tex = Path(tmp) / "figure.tex"
        tex.write_text(src, encoding="utf-8")
        proc = subprocess.run([TECTONIC, "--chatter", "minimal", "--outdir", tmp, str(tex)],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)
        pdf = Path(tmp) / "figure.pdf"
        if proc.returncode != 0 or not pdf.exists():
            lines = [l for l in (proc.stdout + proc.stderr).splitlines() if l.strip()]
            raise UserError(f"the tikz block at line {line} does not compile", 3, details=lines[-8:])
        svg = Path(tmp) / "figure.svg"
        subprocess.run([cairo, "-svg", str(pdf), str(svg)], check=True,
                       stdin=subprocess.DEVNULL, capture_output=True)
        # Enlarge the declared size (the viewBox keeps the drawing) so 10pt LaTeX text
        # shows at the 16pt body size; the figure templates still shrink it to fit.
        text = svg.read_text(encoding="utf-8")
        text = re.sub(r'(<svg[^>]*?\s(?:width|height)=")([\d.]+)pt"',
                      lambda m: f'{m.group(1)}{float(m.group(2)) * TIKZ_SCALE:.2f}pt"', text, count=1)
        text = re.sub(r'(<svg[^>]*?\s(?:height)=")([\d.]+)pt"',
                      lambda m: f'{m.group(1)}{float(m.group(2)) * TIKZ_SCALE:.2f}pt"', text, count=1)
        atomic_write(dst, text.encode("utf-8"))


_LZ_KEY = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="


def lz_decompress_base64(s):
    """lz-string's decompressFromBase64, which Excalidraw uses for `compressed-json`."""
    s = re.sub(r"\s+", "", s)
    if not s:
        return ""
    rev = {c: i for i, c in enumerate(_LZ_KEY)}
    length, reset = len(s), 32
    get = lambda i: rev.get(s[i], 0) if i < length else 0
    state = {"val": get(0), "pos": reset, "index": 1}

    def read(n):
        bits, power = 0, 1
        while power != 1 << n:
            resb = state["val"] & state["pos"]
            state["pos"] >>= 1
            if state["pos"] == 0:
                state["pos"] = reset
                state["val"] = get(state["index"])
                state["index"] += 1
            bits |= (1 if resb > 0 else 0) * power
            power <<= 1
        return bits

    first = read(2)
    if first == 2:
        return ""
    c = chr(read(8 if first == 0 else 16))
    dictionary = [None, None, None, c]
    enlarge, num_bits, w, out = 4, 3, c, [c]
    while True:
        if state["index"] > length:
            return ""
        cc = read(num_bits)
        if cc in (0, 1):
            dictionary.append(chr(read(8 if cc == 0 else 16)))
            cc = len(dictionary) - 1
            enlarge -= 1
        elif cc == 2:
            return "".join(out)
        if enlarge == 0:
            enlarge, num_bits = 1 << num_bits, num_bits + 1
        if cc < len(dictionary) and dictionary[cc] is not None:
            entry = dictionary[cc]
        elif cc == len(dictionary):
            entry = w + w[0]
        else:
            raise UserError("an Excalidraw drawing could not be decompressed", 1)
        out.append(entry)
        dictionary.append(w + entry[0])
        enlarge -= 1
        if enlarge == 0:
            enlarge, num_bits = 1 << num_bits, num_bits + 1
        w = entry


def excalidraw_elements(path: Path):
    """The drawing's live elements, reduced to what a redraw needs."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```compressed-json\n(.*?)\n```", text, re.S)
    if m:
        data = json.loads(lz_decompress_base64(m.group(1)))
    else:
        m = re.search(r"```json\n(.*?)\n```", text, re.S)
        if not m:
            raise UserError(f"no drawing data in {rel(path)}")
        data = json.loads(m.group(1))
    keep = ("id", "type", "x", "y", "width", "height", "angle", "strokeColor", "backgroundColor",
            "strokeStyle", "text", "points", "startArrowhead", "endArrowhead", "containerId")
    out = []
    for e in data.get("elements", []):
        if e.get("isDeleted"):
            continue
        d = {k: e[k] for k in keep if k in e and e[k] not in (None, "", [])}
        for end in ("startBinding", "endBinding"):
            if e.get(end):
                d[end] = e[end].get("elementId")
        out.append(d)
    return out


def sketches(note: Path):
    plan, _ = make_plan(note)
    found = []
    for s in plan["slides"]:
        for sk in s["sketches"]:
            entry = dict(sk, slide=s["index"], label=s["label"])
            if sk["path"] and sk["kind"] == "excalidraw":
                entry["elements"] = excalidraw_elements(VAULT / sk["path"])
            found.append(entry)
    data(json.dumps({"sketches": found}, indent=2, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- render

def marp_exe():
    exe = shutil.which("marp")
    if not exe:
        raise UserError("marp is not installed - run: brew install marp-cli "
                        "(or: npm install -g @marp-team/marp-cli)")
    return exe


def run_marp(args, cwd):
    env = {**os.environ, "CHROME_PATH": CHROME} if Path(CHROME).exists() else None
    proc = subprocess.run([marp_exe(), "--theme-set", str(THEME_DIR), "--html", "--allow-local-files", *args],
                          cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise UserError("marp failed", 1, details=proc.stderr.strip().splitlines()[-5:])
    return proc


def render(folder: Path, name: str, deck_text: str):
    tmp_md = folder / f".{name}.render.md"
    tmp_html = folder / f".{name}.render.html"
    tmp_pdf = folder / f".{name}.render.pdf"
    try:
        tmp_md.write_text(strip_data_block(deck_text), encoding="utf-8")
        run_marp([tmp_md.name, "-o", tmp_html.name], folder)
        run_marp(["--pdf", "--pdf-notes", tmp_md.name, "-o", tmp_pdf.name], folder)
        html = tmp_html.read_text(encoding="utf-8")

        def embed(m):
            path = folder / m.group(2)
            mime = MIME.get(path.suffix.lower(), "application/octet-stream")
            return f'{m.group(1)}"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"'
        html = re.sub(r'(src=)"(assets/[^"]+)"', embed, html)
        atomic_write(folder / f"{name}.html", html.encode("utf-8"))
        os.replace(tmp_pdf, folder / f"{name}.pdf")
        return len(html.encode("utf-8")), (folder / f"{name}.pdf").stat().st_size
    finally:
        for t in (tmp_md, tmp_html, tmp_pdf):
            if t.exists():
                t.unlink()


# ---------------------------------------------------------------------------- check

PROBE = r"""
window.addEventListener('load', () => setTimeout(() => {
  const out = [];
  document.querySelectorAll('section[id]').forEach((s, i) => {
    const sb = s.getBoundingClientRect(), cs = getComputedStyle(s), k = sb.width / 1280;
    const bottom = sb.bottom - parseFloat(cs.paddingBottom) * k, right = sb.right - parseFloat(cs.paddingRight) * k;
    let over = 0, what = '', wide = 0, wwhat = '';
    s.querySelectorAll('*').forEach(el => {
      if (el.closest('.footnotes') || el.closest('.logos') || el.tagName === 'FOOTER' || el.closest('mjx-container svg *')) return;
      const r = el.getBoundingClientRect(); if (!r.height) return;
      const label = el.tagName.toLowerCase() + ' "' + (el.textContent || el.getAttribute('alt') || '').trim().slice(0, 60) + '"';
      if (r.bottom - bottom > over) { over = r.bottom - bottom; what = label; }
      if (r.right - right > wide) { wide = r.right - right; wwhat = label; }
    });
    out.push({slide: i + 1, overflow: Math.round(over / k), overflowing: what, wide: Math.round(wide / k), widening: wwhat});
  });
  document.body.setAttribute('data-overflow', JSON.stringify(out));
}, 1500));
"""


def check(note: Path, args):
    note = note.resolve()
    name, folder, deck_md = deck_paths(note)
    html_path = folder / f"{name}.html"
    if not html_path.exists():
        raise UserError(f"no rendered deck at {html_path} - run build first")
    if not Path(CHROME).exists():
        raise UserError(f"Google Chrome not found at {CHROME} - set CHROME_PATH")
    data_, _ = read_data_block(deck_md)
    order = (data_ or {}).get("order", [])
    with tempfile.TemporaryDirectory(prefix=f"{APP}-") as tmp:
        probe = Path(tmp) / "probe.html"
        probe.write_text(html_path.read_text(encoding="utf-8") + f"<script>{PROBE}</script>", encoding="utf-8")
        proc = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                               "--window-size=1280,720", "--virtual-time-budget=6000", "--dump-dom", probe.as_uri()],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
        m = re.search(r'data-overflow="([^"]*)"', proc.stdout)
        if not m:
            raise UserError("could not measure the deck in Chrome", 1)
        import html as htmlmod
        rows = json.loads(htmlmod.unescape(m.group(1)))
    bad = [r for r in rows if r["overflow"] > 0 or r["wide"] > 1]
    for r in rows:
        r["label"] = order[r["slide"] - 1] if r["slide"] - 1 < len(order) else None
    png_dir = None
    if args.png:
        png_dir = Path(tempfile.mkdtemp(prefix=f"{APP}-{name}-png-"))
        tmp_md = folder / f".{name}.png.md"
        try:
            tmp_md.write_text(strip_data_block(deck_md.read_text(encoding="utf-8")), encoding="utf-8")
            run_marp(["--images", "png", tmp_md.name, "-o", str(png_dir / f"{name}.png")], folder)
        finally:
            if tmp_md.exists():
                tmp_md.unlink()
    if args.json:
        data(json.dumps({"slides": rows, "png_dir": str(png_dir) if png_dir else None}, indent=2))
    else:
        if bad:
            lines = []
            for r in bad:
                bits = []
                if r["overflow"] > 0:
                    bits.append(f"{r['overflow']} px past the bottom ({r['overflowing']})")
                if r["wide"] > 1:
                    bits.append(f"{r['wide']} px past the right ({r['widening']})")
                lines.append(f"slide {r['slide']}{' (' + r['label'] + ')' if r['label'] else ''}: " + "; ".join(bits))
            result(f"Overflow in {plural(len(bad), 'slide')} of {len(rows)} - {html_path}", *lines)
        else:
            result(f"No overflow - {plural(len(rows), 'slide')} in {html_path}")
        if png_dir:
            result(f"Slide images in {png_dir}")
    return 1 if bad else 0


# --------------------------------------------------------------------------- unused

def unused(note: Path, args):
    note = note.resolve()
    folders = []
    for f in (note.parent / "Attachments", note.parent / "attachments"):
        # macOS is case-insensitive: both spellings can be the same folder
        if f.is_dir() and not any(f.samefile(g) for g in folders):
            folders.append(f)
    candidates = [p for f in folders for p in sorted(f.iterdir()) if p.is_file() and not p.name.startswith(".")]
    if not candidates:
        result(f"Nothing unused - {rel(note)} has no attachments folder")
        return 0
    corpus = []
    for f in vault_files():
        if f.suffix == ".md":
            try:
                corpus.append(f.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                pass
    text = "\n".join(corpus)
    idle = [p for p in candidates if p.name not in text]
    if not idle:
        result(f"Nothing unused - every attachment beside {rel(note)} is embedded somewhere")
        return 0
    size = sum(p.stat().st_size for p in idle)
    heading = f"Unused attachments (embedded by no note in the vault: {plural(len(idle), 'file')}, {human_bytes(size)}):"
    if not args.trash or args.dry_run:
        result(heading, *[f"{p.name} ({human_bytes(p.stat().st_size)})" for p in idle])
        return 0
    if not args.yes:
        if not sys.stdin.isatty():
            result(heading, *[p.name for p in idle], "nothing moved - pass --yes to move them to the Trash")
            return 0
        print(f"Move {plural(len(idle), 'file')} ({human_bytes(size)}) to the Trash? [y/N] ", file=sys.stderr, end="", flush=True)
        try:
            answer = input().strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = ""
        if answer not in ("y", "yes"):
            diag("nothing was changed")
            return 130
    trash(idle)
    result(f"Moved {plural(len(idle), 'file')} ({human_bytes(size)}) to the Trash (recoverable via Finder > Trash).",
           *[p.name for p in idle])
    return 0


# ------------------------------------------------------------------------------ cli

class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"usage: {APP} {{plan,build,check,unused,sketch}} NOTE [options]", file=sys.stderr)
        print(f"{APP}: error: {message}", file=sys.stderr)
        print(f"Try '{APP} --help'.", file=sys.stderr)
        raise SystemExit(2)


def build_parser():
    p = Parser(
        prog=APP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Build a Marp slide deck in <output_dir>/<note>/ from a presentation note.",
        epilog=f"""commands:
  plan NOTE     print the parsed note as JSON (slides, automatic templates, images,
                syntax errors, previous decisions); exits 2 when the note has errors
  build NOTE    read decisions JSON on stdin; write <note>.md, .html, .pdf and assets/
  check NOTE    measure every slide for overflow; exits 1 when any slide overflows
  unused NOTE   list attachments beside the note that no note in the vault embeds
  sketch NOTE   print each sketch (Excalidraw drawing or `|sketch` image) as JSON,
                Excalidraw drawings decoded to their shapes, arrows and labels

behaviour:
  Never prompts except `unused --trash` at a terminal; without a terminal it lists
  and changes nothing unless --yes is given. build refuses to replace a deck .md it
  did not write unless --force. Assets are WebP-lossless copies (pixel-identical);
  originals are never modified. Stale assets go to the Trash (trash, trash-put
  or gio). --dry-run outranks --yes.

roots:
  The notes root (image search, default output) is --root, then $SLIDES_ROOT,
  then "root" in ~/.config/shimlab-skills/slides/config.json, then the nearest
  folder above the note holding .obsidian or .git, then the note's own folder.
  Decks go to "output_dir" in the config, default <root>/outputs/slides.

decisions (stdin for build):
  {{"slides": [{{"label": "...", "template": "figure", "modifiers": ["fill"],
               "heading": "for title: [suggested]", "captions": ["for Figure: [suggested]"],
               "alt": {{"image name": "description"}},
               "images": [{{"file": "assets/<deck>-edit-01.webp", "label": ""}}]}}]}}
  one entry per slide, in order; "template": null takes the automatic template.

examples:
  python3 scripts/{APP}.py plan ~/notes/talk.md
  python3 scripts/{APP}.py build ~/notes/talk.md < decisions.json
  python3 scripts/{APP}.py check ~/notes/talk.md --png
  python3 scripts/{APP}.py unused ~/notes/talk.md --trash --yes
""",
    )
    p.add_argument("--version", action="version",
                   version=f"{APP} {__version__} (python {sys.version.split()[0]})")
    p.add_argument("command", choices=("plan", "build", "check", "unused", "sketch"), help="what to do")
    p.add_argument("note", metavar="NOTE", help="the presentation note (path, relative or absolute)")
    p.add_argument("--root", metavar="PATH", help="notes root, overriding $SLIDES_ROOT and the config file")
    p.add_argument("--dry-run", "-n", action="store_true", help="report what would be written; change nothing")
    p.add_argument("--force", "-f", action="store_true", help="build: replace a deck .md that build-deck did not write")
    p.add_argument("--json", action="store_true", help="check: print the measurements as JSON")
    p.add_argument("--png", action="store_true", help="check: also export every slide as a PNG to a temporary folder")
    p.add_argument("--trash", action="store_true", help="unused: move the unused attachments to the Trash")
    p.add_argument("--yes", "-y", action="store_true", help="unused: answer yes to the Trash confirmation")
    p.add_argument("--quiet", "-q", action="store_true", help="print nothing on success")
    p.add_argument("--verbose", "-v", action="store_true", help="also report each asset written")
    return p


def resolve_root(args, note: Path):
    """--root > $SLIDES_ROOT > config "root" > .obsidian/.git ancestor > note folder."""
    if args.root:
        p = Path(args.root).expanduser().resolve()
        if not p.is_dir():
            raise UserError(f"--root is not a directory: {p}")
        return p, "--root"
    env = os.environ.get("SLIDES_ROOT")
    if env and Path(env).expanduser().is_dir():
        return Path(env).expanduser().resolve(), "$SLIDES_ROOT"
    cfg = user_config()
    if cfg.get("root") and Path(cfg["root"]).expanduser().is_dir():
        return Path(cfg["root"]).expanduser().resolve(), "config root"
    for parent in note.resolve().parents:
        if (parent / ".obsidian").is_dir() or (parent / ".git").exists():
            return parent, f"{'.obsidian' if (parent / '.obsidian').is_dir() else '.git'} folder"
    return note.resolve().parent, "the note's folder"


def resolve_note(arg, root_arg=None):
    p = Path(arg).expanduser()
    if not p.is_absolute() and not p.exists() and root_arg:
        p = Path(root_arg).expanduser() / arg
    if not p.is_file():
        raise UserError(f"note not found: {arg}")
    if p.suffix != ".md":
        raise UserError(f"not a markdown note: {arg}")
    return p


def main():
    global _QUIET, _VERBOSE, VAULT, SLIDES_OUT
    args = build_parser().parse_args()
    _QUIET, _VERBOSE = args.quiet, args.verbose
    try:
        note = resolve_note(args.note, args.root)
        VAULT, why = resolve_root(args, note)
        out = user_config().get("output_dir")
        SLIDES_OUT = Path(out).expanduser().resolve() if out else VAULT / "outputs" / "slides"
        vdiag(f"root {VAULT} (from {why}); decks in {SLIDES_OUT}")
        if args.command == "plan":
            plan, _ = make_plan(note)
            data(json.dumps(plan, indent=2, ensure_ascii=False))
            return 2 if plan["errors"] else 0
        if args.command == "build":
            if sys.stdin.isatty():
                raise UserError("build reads the decisions JSON on stdin and stdin is a terminal")
            try:
                decisions = json.load(sys.stdin)
            except json.JSONDecodeError as exc:
                raise UserError(f"decisions are not valid JSON: {exc}")
            return build(note, decisions, args)
        if args.command == "check":
            return check(note, args)
        if args.command == "sketch":
            return sketches(note)
        return unused(note, args)
    except UserError as exc:
        diag(str(exc))
        for d in exc.details:
            print(f"  {d}", file=sys.stderr)
        return exc.code
    except KeyboardInterrupt:
        diag("interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
