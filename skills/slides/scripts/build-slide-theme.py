#!/usr/bin/env python3
"""build-slide-theme - generate the Marp theme's token and font CSS from palette.md.

palette.md is the single source of truth for the slide theme. Its YAML
frontmatter holds every colour, font, size and weight; this script turns them into two
Marp theme files that the hand-written theme (theme/brain.css) imports:

  tokens.css       /* @theme tokens */       CSS custom properties
  brain-fonts.css  /* @theme brain-fonts */  @font-face rules, fonts inlined as base64

Fonts are inlined because both renderers resolve a relative url() against the deck's
folder, not the theme's: the Obsidian Marp plugin injects the theme under a <base> set
to the deck folder, and marp-cli inlines theme CSS into the output. A data: URL is the
one form that works in the plugin preview, the HTML and the PDF alike.

Every file directly in theme/ is parsed as a theme by the Obsidian plugin,
so nothing but theme CSS may live there; the font sources sit in fonts/.

Standard library only, so the frontmatter reader handles the flat `key: value` subset
that Obsidian's Properties panel writes, not general YAML.

Usage: python3 scripts/build-slide-theme.py [--dry-run] [--force] [--quiet] [--verbose]
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import sys
from pathlib import Path

__version__ = "1.0.0"
APP = "build-slide-theme"
MARKER = f"generated-by: {APP}"

SLIDES = Path(__file__).resolve().parent.parent  # this skill's folder
PALETTE = SLIDES / "palette.md"
FONTS = SLIDES / "fonts"
THEME = SLIDES / "theme"
TOKENS_CSS = THEME / "tokens.css"
FONTS_CSS = THEME / "brain-fonts.css"

COLOUR_KEYS = ("color-bg", "color-surface", "color-text", "color-h1", "color-h2",
               "color-muted", "color-border", "color-accent-1")
# Colours outside the four-colour slide limit (palette.md rule 6): the heading divider's
# outer bars, and the extra accents TikZ figures may use.
EXTRA_COLOUR_KEYS = ("color-divider-faint", "color-divider-deep", "color-accent-2", "color-accent-3")
CODE_KEYS = ("code-keyword", "code-function", "code-constant", "code-string",
             "code-builtin", "code-comment", "code-tag")
FONT_KEYS = ("font-sans", "font-mono")
SIZE_KEYS = ("size-h1", "size-h2", "size-body", "size-caption", "size-footnote",
             "size-code", "size-slide-number")
WEIGHT_KEYS = ("weight-heading", "weight-bold", "weight-accent")
LINE_KEYS = ("line-divider",)
PX_KEYS = ("divider-thickness", "divider-gap")
SHARE_KEYS = ("divider-share-faint", "divider-share-accent", "divider-share-deep")
TOKEN_KEYS = (COLOUR_KEYS + EXTRA_COLOUR_KEYS + CODE_KEYS + FONT_KEYS + SIZE_KEYS + WEIGHT_KEYS
              + LINE_KEYS + PX_KEYS + SHARE_KEYS)

FALLBACK = {
    "font-sans": '-apple-system, "Helvetica Neue", Arial, sans-serif',
    "font-mono": "Menlo, Consolas, monospace",
}

# Text colours checked against the background. Body-size text needs 4.5:1 (WCAG AA).
# The accent is only ever bold and at least 16pt, which WCAG counts as large text, so
# 3:1 is its floor (palette.md rule 7). Code colours are GitHub's syntax palette, exempt
# from both this check and the four-colour limit, like images.
CONTRAST_FLOORS = (("color-text", 4.5), ("color-h1", 4.5), ("color-h2", 4.5),
                   ("color-muted", 4.5), ("color-accent-1", 3.0))
MAX_DISTINCT_COLOURS = 4

_QUIET = False
_VERBOSE = False
_STDOUT_USED = False


class UserError(Exception):
    def __init__(self, message, code=2, details=()):
        super().__init__(message)
        self.code = code
        self.details = details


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


def plural(n, singular, plural_form=None):
    if n == 1:
        return f"{n} {singular}"
    return f"{n} {plural_form or singular + 's'}"


def human_bytes(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def rel(path: Path):
    return path.relative_to(SLIDES).as_posix()


# ------------------------------------------------------------------------ atomic io

def atomic_write_text(path: Path, text: str):
    """Temp file in the same directory, fsync, os.replace, fsync the dir, unlink the
    temp in a finally (cli-conventions 4.5)."""
    tmp = path.with_name(f".{path.name}.{APP}-{os.getpid()}.tmp")
    try:
        with open(tmp, "wb") as fh:
            fh.write(text.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        dfd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


# ----------------------------------------------------------------------- palette.md

def read_frontmatter(path: Path):
    """Flat `key: value` pairs from the frontmatter block. Block-list items (the
    `  - x` lines Obsidian writes for tags) are skipped: no token is a list."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise UserError(f"palette not found: {path}")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise UserError(f"no frontmatter in {rel(path)}: the first line must be ---")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise UserError(f"unterminated frontmatter in {rel(path)}: no closing ---")
    fields = {}
    for n, line in enumerate(lines[1:end], start=2):
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise UserError(f"{rel(path)} line {n} is not key: value - {line.strip()}")
        fields[key.strip()] = unquote(value.strip(), rel(path), n)
    return fields


def unquote(value, where, n):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    # An unquoted `#` starts a YAML comment, so `color-bg: #FFF` is really empty.
    return re.split(r"\s+#|^#", value, maxsplit=1)[0].strip()


def validate(fields):
    """Every token present and well-formed. Collects all problems before failing, so
    one run reports everything that needs fixing."""
    problems = []
    tokens = {}
    for key in TOKEN_KEYS:
        if key not in fields:
            problems.append(f"{key}: missing")
            continue
        value = fields[key]
        if key in COLOUR_KEYS + EXTRA_COLOUR_KEYS + CODE_KEYS:
            if not value:
                problems.append(f'{key}: empty - quote hex colours, e.g. "#0088FF"')
            elif not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
                problems.append(f"{key}: not a #RRGGBB colour - {value}")
            else:
                tokens[key] = value.upper()
        elif key in FONT_KEYS:
            if not value or '"' in value or ";" in value:
                problems.append(f"{key}: not a font family name - {value}")
            else:
                tokens[key] = value
        elif key in SIZE_KEYS:
            try:
                size = float(value)
            except ValueError:
                size = 0
            if not 4 <= size <= 200:
                problems.append(f"{key}: not a size in points between 4 and 200 - {value}")
            else:
                tokens[key] = f"{size:g}"
        elif key in LINE_KEYS:
            try:
                width = float(value)
            except ValueError:
                width = 0
            if not 0.25 <= width <= 10:
                problems.append(f"{key}: not a line width in px between 0.25 and 10 - {value}")
            else:
                tokens[key] = f"{width:g}"
        elif key in PX_KEYS + SHARE_KEYS:
            hi = 40 if key in PX_KEYS else 100
            try:
                number = float(value)
            except ValueError:
                number = -1
            if not 0 <= number <= hi:
                problems.append(f"{key}: not a number between 0 and {hi} - {value}")
            else:
                tokens[key] = f"{number:g}"
        else:
            if not re.fullmatch(r"[1-9]00", value):
                problems.append(f"{key}: not a font weight 100 to 900 - {value}")
            else:
                tokens[key] = value
    if problems:
        raise UserError(f"{rel(PALETTE)} has {plural(len(problems), 'problem')}",
                        details=problems)
    return tokens


# ------------------------------------------------------------------------- checks

def luminance(hex_colour):
    channels = []
    for i in (1, 3, 5):
        c = int(hex_colour[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_palette(tokens):
    bg = tokens["color-bg"]
    for key, floor in CONTRAST_FLOORS:
        ratio = contrast(tokens[key], bg)
        vdiag(f"contrast {key} {tokens[key]} on {bg}: {ratio:.2f}:1")
        if ratio < floor:
            warn(f"{key} {tokens[key]} is {ratio:.2f}:1 on {bg}, below {floor:g}:1")
    distinct = sorted({tokens[k] for k in COLOUR_KEYS})
    if len(distinct) > MAX_DISTINCT_COLOURS:
        warn(f"{len(distinct)} distinct colours ({', '.join(distinct)}); "
             f"the palette allows {MAX_DISTINCT_COLOURS}")
    return distinct


# --------------------------------------------------------------------------- fonts

def kebab(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def font_files(family):
    """{(weight, style): path} for fonts/<kebab>-<weight>[-italic].woff2."""
    pattern = re.compile(rf"{re.escape(kebab(family))}-([1-9]00)(-italic)?\.woff2")
    found = {}
    if FONTS.is_dir():
        for path in sorted(FONTS.iterdir()):
            m = pattern.fullmatch(path.name)
            if m:
                found[(m.group(1), "italic" if m.group(2) else "normal")] = path
    return found


def needed_faces(tokens):
    """The faces the theme actually uses, for the missing-file warning."""
    sans = {("400", "normal"), ("400", "italic"), (tokens["weight-heading"], "normal"),
            (tokens["weight-bold"], "normal"), (tokens["weight-accent"], "normal")}
    mono = {("400", "normal"), (tokens["weight-bold"], "normal")}
    return {"font-sans": sans, "font-mono": mono}


def build_fonts_css(tokens):
    blocks, count, raw = [], 0, 0
    needed = needed_faces(tokens)
    for key in FONT_KEYS:
        family = tokens[key]
        files = font_files(family)
        if not files:
            warn(f"no font files for {family} in {rel(FONTS)}; slides fall back to "
                 f"{FALLBACK[key].split(',')[0]} wherever {family} is not installed")
            continue
        missing = sorted(needed[key] - set(files))
        if missing:
            faces = ", ".join(f"{w} {s}" for w, s in missing)
            warn(f"{family} has no file for {faces}; the browser will synthesise it")
        for (weight, style), path in sorted(files.items()):
            payload = path.read_bytes()
            raw += len(payload)
            count += 1
            vdiag(f"inlining {path.name} ({human_bytes(len(payload))})")
            blocks.append(
                "@font-face {\n"
                f'  font-family: "{family}";\n'
                f"  font-style: {style};\n"
                f"  font-weight: {weight};\n"
                "  font-display: block;\n"
                f'  src: url("data:font/woff2;base64,{base64.b64encode(payload).decode()}")'
                ' format("woff2");\n'
                "}\n"
            )
    header = (
        "/* @theme brain-fonts */\n"
        f"/* {MARKER} {__version__} from {rel(PALETTE)} and {rel(FONTS)}/. Do not edit:\n"
        f"   add or remove .woff2 files there, then run python3 scripts/{APP}.py. */\n"
    )
    return header + "\n" + "\n".join(blocks), count, raw


# -------------------------------------------------------------------------- tokens

def build_tokens_css(tokens):
    lines = []
    for key in COLOUR_KEYS + EXTRA_COLOUR_KEYS + CODE_KEYS:
        lines.append(f"  --{key}: {tokens[key]};")
    for key in FONT_KEYS:
        lines.append(f'  --{key}: "{tokens[key]}", {FALLBACK[key]};')
    for key in SIZE_KEYS:
        lines.append(f"  --{key}: {tokens[key]}pt;")
    for key in WEIGHT_KEYS:
        lines.append(f"  --{key}: {tokens[key]};")
    for key in LINE_KEYS + PX_KEYS:
        lines.append(f"  --{key}: {tokens[key]}px;")
    for key in SHARE_KEYS:
        lines.append(f"  --{key}: {tokens[key]};")
    return (
        "/* @theme tokens */\n"
        f"/* {MARKER} {__version__} from {rel(PALETTE)}. Do not edit: change the\n"
        f"   palette, then run python3 scripts/{APP}.py. */\n"
        "\n"
        ":root {\n" + "\n".join(lines) + "\n}\n"
    )


# ---------------------------------------------------------------------------- write

def plan_write(path: Path, text: str, force: bool):
    """'unchanged', 'create' or 'update'. Refuses to replace a file this script did not
    write, identified by the marker inside it rather than by name (4.4)."""
    if not path.exists():
        return "create"
    current = path.read_text(encoding="utf-8", errors="replace")
    if current == text:
        return "unchanged"
    if MARKER not in current and not force:
        raise UserError(f"refusing to overwrite {path}: it was not written by {APP}. "
                        "Move it aside or pass --force.")
    return "update"


def run(args):
    tokens = validate(read_frontmatter(PALETTE))
    distinct = check_palette(tokens)
    if not THEME.is_dir():
        raise UserError(f"theme folder not found: {THEME}")

    tokens_css = build_tokens_css(tokens)
    fonts_css, font_count, font_bytes = build_fonts_css(tokens)
    outputs = [
        (TOKENS_CSS, tokens_css,
         f"{plural(len(TOKEN_KEYS), 'token')}, "
         f"{plural(len(distinct), 'distinct colour')} ({', '.join(distinct)})"),
        (FONTS_CSS, fonts_css,
         f"{plural(font_count, 'font file')} inlined, {human_bytes(font_bytes)} "
         f"({human_bytes(len(fonts_css.encode()))} as css)"),
    ]
    actions = [(path, text, detail, plan_write(path, text, args.force))
               for path, text, detail in outputs]

    if all(action == "unchanged" for *_, action in actions):
        result("Already up to date - " + ", ".join(p.name for p, *_ in actions))
        return 0

    for path, text, detail, action in actions:
        if action == "unchanged":
            vdiag(f"unchanged: {rel(path)}")
            continue
        verb = {"create": "Created", "update": "Updated"}[action]
        if args.dry_run:
            verb = {"create": "Would create", "update": "Would update"}[action]
        else:
            atomic_write_text(path, text)
        result(f"{verb} {path}", detail)
    return 0


# ------------------------------------------------------------------------------ cli

class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"usage: {APP} [options]", file=sys.stderr)
        print(f"{APP}: error: {message}", file=sys.stderr)
        print(f"Try '{APP} --help'.", file=sys.stderr)
        raise SystemExit(2)


def build_parser():
    p = Parser(
        prog=APP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Generate the slide theme's tokens.css and brain-fonts.css in "
            "theme/ from the properties in palette.md."
        ),
        epilog=f"""behaviour:
  Takes no arguments: the palette, font folder and theme folder are fixed paths in
  the vault this script lives in. Writes only files whose content would change, and
  prints one line when nothing would. Refuses to overwrite a tokens.css or
  brain-fonts.css that it did not generate unless --force is given. A malformed
  palette lists every problem and exits 2 without writing. Contrast below WCAG AA
  and more than {MAX_DISTINCT_COLOURS} distinct colours are warnings, not errors.
  Never prompts, so it is safe to run without a terminal.

examples:
  python3 scripts/{APP}.py              rebuild after editing palette.md
  python3 scripts/{APP}.py --dry-run    show what would change
  python3 scripts/{APP}.py -v           also print contrast ratios and font files
  python3 scripts/{APP}.py --force      overwrite hand-edited theme files
""",
    )
    p.add_argument("--version", action="version",
                   version=f"{APP} {__version__} (python {sys.version.split()[0]})")
    p.add_argument("--dry-run", "-n", action="store_true",
                   help="report what would be written; change nothing")
    p.add_argument("--force", "-f", action="store_true",
                   help="overwrite tokens.css or brain-fonts.css even if this script "
                        "did not write them")
    p.add_argument("--quiet", "-q", action="store_true",
                   help="print nothing on success; warnings and errors still show")
    p.add_argument("--verbose", "-v", action="store_true",
                   help="also report contrast ratios and each font file inlined")
    return p


def main():
    global _QUIET, _VERBOSE
    args = build_parser().parse_args()
    _QUIET, _VERBOSE = args.quiet, args.verbose
    try:
        return run(args)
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
