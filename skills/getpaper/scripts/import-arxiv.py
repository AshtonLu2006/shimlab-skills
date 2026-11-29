#!/usr/bin/env python3
"""getpaper - import an arXiv paper as a Markdown note plus its PDF.

The note goes to <dest>/<field>/<base>.md and the PDF to
<dest>/<field>/attachments/<base>.pdf. The note carries YAML frontmatter, the abstract,
a source table and an embed of the PDF (an Obsidian wikilink by default, or a standard
Markdown image link with "embed": "markdown" in the config).

Standard library only, deliberately. Everything this needs -- HTTPS, Atom, JSON, HTML
-- is in the stdlib, so unlike mergepdf there is no venv to bootstrap and nothing that
breaks when Homebrew upgrades Python.

Metadata is read from the arxiv.org abs page, falling back to export.arxiv.org and then
to OpenAlex. OpenAlex is last because it carries no arXiv categories, so a paper resolved
there gets no default field or category tags. The abs page comes first because
export.arxiv.org rate-limits the shared campus address and can take 31s to say so (in a
2026-09-30 trial it failed 10 of 11 lookups while the abs page answered all 11 in
~0.1s), which is why its timeout is short and why there are three sources rather than
one.

Usage: python3 import-arxiv.py [options] [PAPER]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

__version__ = "1.0.0"
APP = "getpaper"

CONFIG_DIR = Path(
    os.environ.get("GETPAPER_CONFIG_DIR")
    or (Path.home() / ".config" / "shimlab-skills" / APP)
)
CONFIG_JSON = CONFIG_DIR / "config.json"
TAXONOMY_CACHE = CONFIG_DIR / "taxonomy.json"

ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_ABS = "https://arxiv.org/abs/"
ARXIV_PDF = "https://arxiv.org/pdf/"
ARXIV_TAXONOMY = "https://arxiv.org/category_taxonomy"
OPENALEX_WORKS = "https://api.openalex.org/works"

# arXiv asks for a descriptive agent; naming the tool and a contact page is the norm.
USER_AGENT = f"{APP}/{__version__} (+https://arxiv.org/help/api/user-manual)"

# Short, because export.arxiv.org tarpits a rate-limited client for up to 31s before
# returning 429. Failing over to a source that answers in 0.05s beats waiting.
ARXIV_TIMEOUT = 8.0
OPENALEX_TIMEOUT = 12.0
SCRAPE_TIMEOUT = 12.0

DEFAULT_PDF_WARN_MB = 25
DEFAULT_TAXONOMY_MAX_AGE_DAYS = 90
TITLE_SLUG_CAP = 60
COLUMN_CAP = 58

RAW_REQUIRED = ("type", "title", "source", "date_ingested", "status", "tags")

# A first author whose last token is one of these is an organisation, not a person,
# so the citation key keeps the whole name rather than a meaningless surname.
CORPORATE_TAIL = {
    "team", "lab", "labs", "group", "ai", "research", "institute", "collaboration",
    "consortium", "project", "inc", "ltd", "llc", "corporation", "foundation",
    "technologies", "intelligence",
}
NAME_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "phd", "md"}
NOBILIARY = {
    "van", "von", "de", "del", "della", "da", "di", "du", "la", "le", "ten", "ter",
    "dos", "das", "der", "den", "el", "al",
}

# NFKD does not decompose these, so they survive into a filename unless mapped here.
FOLD_EXTRA = {
    "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d",
    "Đ": "D", "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe",
    "Œ": "OE", "þ": "th", "Þ": "Th", "ð": "d", "Ð": "D",
    "ı": "i", "’": "", "‘": "", "“": "", "”": "",
}

# Last-resort table, used only when the cache is absent and the fetch fails. Covers the
# categories a machine-learning reader actually meets; anything else degrades to the
# bare code with a warning, which is visible rather than silently wrong.
VENDORED_TAXONOMY = {
    "cs.AI": "Artificial Intelligence", "cs.AR": "Hardware Architecture",
    "cs.CC": "Computational Complexity", "cs.CE": "Computational Engineering, Finance, and Science",
    "cs.CG": "Computational Geometry", "cs.CL": "Computation and Language",
    "cs.CR": "Cryptography and Security", "cs.CV": "Computer Vision and Pattern Recognition",
    "cs.CY": "Computers and Society", "cs.DB": "Databases",
    "cs.DC": "Distributed, Parallel, and Cluster Computing", "cs.DL": "Digital Libraries",
    "cs.DM": "Discrete Mathematics", "cs.DS": "Data Structures and Algorithms",
    "cs.ET": "Emerging Technologies", "cs.FL": "Formal Languages and Automata Theory",
    "cs.GT": "Computer Science and Game Theory", "cs.GR": "Graphics",
    "cs.HC": "Human-Computer Interaction", "cs.IR": "Information Retrieval",
    "cs.IT": "Information Theory", "cs.LG": "Machine Learning", "cs.LO": "Logic in Computer Science",
    "cs.MA": "Multiagent Systems", "cs.MM": "Multimedia", "cs.MS": "Mathematical Software",
    "cs.NE": "Neural and Evolutionary Computing", "cs.NI": "Networking and Internet Architecture",
    "cs.OS": "Operating Systems", "cs.PF": "Performance", "cs.PL": "Programming Languages",
    "cs.RO": "Robotics", "cs.SC": "Symbolic Computation", "cs.SD": "Sound",
    "cs.SE": "Software Engineering", "cs.SI": "Social and Information Networks",
    "cs.SY": "Systems and Control",
    "stat.AP": "Applications", "stat.CO": "Computation", "stat.ME": "Methodology",
    "stat.ML": "Machine Learning", "stat.TH": "Statistics Theory",
    "math.CO": "Combinatorics", "math.IT": "Information Theory", "math.NA": "Numerical Analysis",
    "math.OC": "Optimization and Control", "math.PR": "Probability", "math.ST": "Statistics Theory",
    "eess.AS": "Audio and Speech Processing", "eess.IV": "Image and Video Processing",
    "eess.SP": "Signal Processing", "eess.SY": "Systems and Control",
    "q-bio.NC": "Neurons and Cognition", "econ.EM": "Econometrics",
}


class UserError(Exception):
    """A problem worth reporting plainly, with an exit code from the closed set."""

    def __init__(self, message, code=2, details=None):
        super().__init__(message)
        self.code = code
        # A list, not embedded newlines: cli-conventions 1.12 forbids "\n" inside a
        # message string, and mergepdf violating that is a listed non-conformance.
        self.details = details or []


# --------------------------------------------------------------------------- output
# Every stdout write in this program goes through result() or data(). That is what
# makes --quiet actually quiet, and what keeps 1.1's prefix rule enforceable in one
# place rather than at ninety call sites.

_QUIET = False
_VERBOSE = False
_STDOUT_USED = False


def diag(msg):
    """Progress or inference disclosure. Prefixed, so stderr (1.1)."""
    print(f"{APP}: {msg}", file=sys.stderr)


def vdiag(msg):
    if _VERBOSE:
        diag(msg)


def warn(msg):
    """The single sanctioned warning form (1.9). Never indented, never shouted."""
    print(f"{APP}: warning: {msg}", file=sys.stderr)


def result(summary, *details):
    """A result block (1.5): capitalised summary with the full path, then two-space
    lowercase fragments."""
    global _STDOUT_USED
    if _QUIET:
        return
    if _STDOUT_USED:
        print()  # blank lines are their own statement, suppressed when first (1.12)
    print(summary)
    for d in details:
        if d:
            print(f"  {d}")
    _STDOUT_USED = True


def data(value):
    """Query-flag output (1.4): bare value, never suppressed by --quiet."""
    global _STDOUT_USED
    print(value)
    _STDOUT_USED = True


def listing(heading, items, empty="none"):
    """A listing (1.6) on stderr, since it accompanies a prompt or a diagnostic.
    The heading names its provenance, which is what makes a surprising result
    self-diagnosing without a -v re-run."""
    print(f"{heading}:", file=sys.stderr)
    if not items:
        print(f"  {empty}", file=sys.stderr)
    for it in items:
        print(f"  {it}", file=sys.stderr)


def plural(n, singular, plural_form=None):
    """Computed plural (1.10). The item(s) form is forbidden, and an irregular plural
    is passed in rather than guessed at."""
    if n == 1:
        return f"{n} {singular}"
    return f"{n} {plural_form or singular + 's'}"


def human_bytes(n):
    if n is None:
        return "unknown size"
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def ask(prompt, default=None):
    """Prompt on stderr, answer from stdin (1.3). EOF or interrupt is a cancel."""
    try:
        print(prompt, file=sys.stderr, end="", flush=True)
        return input().strip()
    except (EOFError, KeyboardInterrupt):
        print(file=sys.stderr)
        raise UserError("cancelled", 130)


def confirm(prompt):
    """Line-based y/N, defaulting to no (4.1). Never a single keystroke."""
    answer = ask(prompt)
    return answer.lower() in ("y", "yes")


# ------------------------------------------------------------------------ atomic io

def _atomic(path: Path, write_fn):
    """Temp file in the same directory, fsync, os.replace, fsync the dir, unlink in a
    finally (3.4, 4.5). Deliberately does NOT copystat: mergepdf copies the victim's
    timestamps onto the replacement, so a destructive overwrite does not even change
    the mtime."""
    tmp = path.with_name(f".{path.name}.{APP}-{os.getpid()}.tmp")
    try:
        with open(tmp, "wb") as fh:
            write_fn(fh)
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


def atomic_write_bytes(path: Path, payload: bytes):
    _atomic(path, lambda fh: fh.write(payload))


def atomic_write_text(path: Path, text: str):
    _atomic(path, lambda fh: fh.write(text.encode("utf-8")))


# ----------------------------------------------------------------------- config/dest

def load_config():
    """Per-tool state at ~/.config/getpaper/config.json (3.1). Unreadable degrades to
    defaults with a warning rather than aborting (3.6)."""
    if not CONFIG_JSON.exists():
        return {}
    try:
        cfg = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            raise ValueError("top level is not an object")
        return cfg
    except (OSError, ValueError) as exc:
        warn(f"could not read {CONFIG_JSON}: {exc}; using defaults")
        return {}


def save_config(updates):
    """Read-modify-write the whole document, preserving foreign keys (3.4). mergepdf
    rebuilding its config from scratch and dropping other tools' keys is a listed
    non-conformance."""
    cfg = {}
    if CONFIG_JSON.exists():
        try:
            loaded = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg = loaded
        except (OSError, ValueError) as exc:
            warn(f"could not read {CONFIG_JSON} before writing: {exc}")
    cfg.setdefault("schema", 1)
    cfg.update(updates)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write_text(CONFIG_JSON, json.dumps(cfg, indent=2) + "\n")
    return cfg


def resolve_dest(args, cfg):
    """--dest > $GETPAPER_DEST > config "dest" > refuse (cli-conventions 3.5).

    dest is the papers root: field folders are created inside it. An explicit value
    that is not a directory is a hard error, never a silent fall-through.
    """
    if args.dest:
        p = Path(args.dest).expanduser().resolve()
        if not p.is_dir():
            raise UserError(f"--dest is not a directory: {p}")
        return p
    env = os.environ.get("GETPAPER_DEST")
    if env:
        p = Path(env).expanduser().resolve()
        if p.is_dir():
            vdiag(f"dest from $GETPAPER_DEST: {p}")
            return p
        warn(f"$GETPAPER_DEST is not a directory, ignoring it: {p}")
    if cfg.get("dest"):
        p = Path(cfg["dest"]).expanduser().resolve()
        if p.is_dir():
            vdiag(f"dest from {CONFIG_JSON}: {p}")
            return p
        warn(f"the dest in {CONFIG_JSON} is not a directory, ignoring it: {p}")
    # Refuse rather than guess (4.6).
    raise UserError(
        "no destination folder. Pass --dest PATH, set $GETPAPER_DEST, "
        f'or add a "dest" key to {CONFIG_JSON}.'
    )


def embed_for(base, cfg):
    if (cfg.get("embed") or "wikilink") == "markdown":
        return f"![{base}.pdf](attachments/{base}.pdf)"
    return f"![[{base}.pdf]]"


# ------------------------------------------------------------------------- http/net

ARXIV_ID_RE = re.compile(r"^(\d{4}\.\d{4,5})(v\d+)?$")
OLD_ARXIV_ID_RE = re.compile(r"^([a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?$")


def http_get(url, timeout, accept=None):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if accept:
        req.add_header("Accept", accept)
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
    vdiag(f"GET {url} -> {len(body)} bytes in {time.monotonic() - start:.2f}s")
    return body


def describe_http_error(exc, elapsed):
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code} after {elapsed:.1f}s"
    if isinstance(exc, urllib.error.URLError):
        return f"{exc.reason} after {elapsed:.1f}s"
    return f"{exc} after {elapsed:.1f}s"


def parse_target(text):
    """('id', base, version|None) or ('title', text)."""
    t = text.strip()
    if not t:
        raise UserError("no paper given. Try 'getpaper --help'.")
    t = re.sub(r"^arxiv:", "", t, flags=re.I).strip()
    if "arxiv.org" in t.lower():
        m = re.search(
            r"arxiv\.org/(?:abs|pdf|html|format)/([a-zA-Z0-9.\-/]+?)(?:\.pdf)?/?(?:[?#].*)?$",
            t, re.I,
        )
        if m:
            t = m.group(1)
    for rx in (ARXIV_ID_RE, OLD_ARXIV_ID_RE):
        m = rx.match(t)
        if m:
            return ("id", m.group(1), m.group(2)[1:] if m.group(2) else None)
    return ("title", text.strip(), None)


# ------------------------------------------------------------------------- metadata

class Paper:
    def __init__(self):
        self.arxiv_id = None      # base, no version
        self.version = None       # "3" or None
        self.title = None
        self.authors = []
        self.published = None     # ISO date of v1
        self.categories = []      # ["cs.LG", "stat.ML"]
        self.primary = None
        self.category_names = {}  # code -> official name, when a source supplies it
        self.abstract = None
        self.provenance = None

    @property
    def versioned_id(self):
        return f"{self.arxiv_id}v{self.version}" if self.version else self.arxiv_id

    @property
    def abs_url(self):
        return f"{ARXIV_ABS}{self.versioned_id}"

    @property
    def pdf_url(self):
        return f"{ARXIV_PDF}{self.versioned_id}"


def collapse_ws(text):
    return re.sub(r"\s+", " ", text or "").strip()


ATOM_NS = {
    "a": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def fetch_arxiv_api(base_id, want_version):
    ident = f"{base_id}v{want_version}" if want_version else base_id
    url = f"{ARXIV_API}?id_list={urllib.parse.quote(ident)}&max_results=1"
    body = http_get(url, ARXIV_TIMEOUT)
    if b"Rate exceeded" in body[:200]:
        raise urllib.error.HTTPError(url, 429, "Rate exceeded", None, None)
    root = ET.fromstring(body)
    entry = root.find("a:entry", ATOM_NS)
    if entry is None:
        raise ValueError("no entry in the feed")
    title = collapse_ws(entry.findtext("a:title", default="", namespaces=ATOM_NS))
    if not title or title.lower() == "error":
        raise ValueError("the feed carries an error entry")
    p = Paper()
    raw_id = entry.findtext("a:id", default="", namespaces=ATOM_NS)
    m = re.search(r"abs/(.+?)(?:v(\d+))?$", raw_id)
    p.arxiv_id = m.group(1) if m else base_id
    p.version = m.group(2) if m and m.group(2) else want_version
    p.title = title
    # Author names can carry a leading space in the feed: <name> Kimi Team</name>.
    p.authors = [
        collapse_ws(n.text)
        for n in entry.findall("a:author/a:name", ATOM_NS)
        if collapse_ws(n.text)
    ]
    published = entry.findtext("a:published", default="", namespaces=ATOM_NS)
    p.published = published[:10] or None
    p.abstract = collapse_ws(entry.findtext("a:summary", default="", namespaces=ATOM_NS))
    pc = entry.find("arxiv:primary_category", ATOM_NS)
    p.primary = pc.get("term") if pc is not None else None
    seen = []
    for c in entry.findall("a:category", ATOM_NS):
        term = c.get("term")
        if term and term not in seen:
            seen.append(term)
    if p.primary and p.primary in seen:
        seen.remove(p.primary)
        seen.insert(0, p.primary)
    p.categories = seen
    p.provenance = "export.arxiv.org/api/query"
    return p


def _openalex_url(path, cfg, **params):
    contact = (cfg or {}).get("contact")
    if contact:
        params["mailto"] = contact
    query = urllib.parse.urlencode(params)
    return f"{path}?{query}" if query else path


def _reconstruct_abstract(inverted):
    if not inverted:
        return None
    positions = []
    for word, idxs in inverted.items():
        for i in idxs:
            positions.append((i, word))
    positions.sort()
    return collapse_ws(" ".join(w for _, w in positions))


def fetch_openalex_doi(base_id, want_version, cfg):
    url = _openalex_url(
        f"{OPENALEX_WORKS}/doi:10.48550/arXiv.{urllib.parse.quote(base_id)}", cfg
    )
    body = http_get(url, OPENALEX_TIMEOUT, accept="application/json")
    d = json.loads(body)
    p = Paper()
    p.arxiv_id = base_id
    p.version = want_version
    p.title = collapse_ws(d.get("title") or d.get("display_name") or "")
    if not p.title:
        raise ValueError("no title in the record")
    p.authors = [
        collapse_ws(a.get("author", {}).get("display_name", ""))
        for a in d.get("authorships", [])
        if a.get("author", {}).get("display_name")
    ]
    p.published = (d.get("publication_date") or "")[:10] or None
    p.abstract = _reconstruct_abstract(d.get("abstract_inverted_index"))
    p.provenance = "api.openalex.org"
    return p


class AbsPageParser(HTMLParser):
    """Reads the Highwire citation_* meta tags plus the abstract and subjects blocks.

    The meta tags are the load-bearing part: they give title, every author surname-first,
    the date and the PDF URL without any layout-dependent parsing.
    """

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
            "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.authors = []
        self._capture = None
        self._depth = 0
        self.abstract_parts = []
        self.subjects_parts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            name, content = a.get("name"), a.get("content")
            if name == "citation_author" and content:
                self.authors.append(content.strip())
            elif name and content:
                self.meta.setdefault(name, content.strip())
        if self._capture:
            # Void elements (<br> in an abstract) never close, so they must not deepen.
            if tag not in self.VOID:
                self._depth += 1
            return
        cls = a.get("class", "")
        if tag == "blockquote" and "abstract" in cls:
            self._capture, self._depth = "abstract", 1
        elif tag == "td" and "subjects" in cls:
            self._capture, self._depth = "subjects", 1

    def handle_endtag(self, tag):
        if self._capture:
            self._depth -= 1
            if self._depth <= 0:
                self._capture = None

    def handle_data(self, text):
        if self._capture == "abstract":
            self.abstract_parts.append(text)
        elif self._capture == "subjects":
            self.subjects_parts.append(text)


def scrape_abs(base_id, want_version):
    ident = f"{base_id}v{want_version}" if want_version else base_id
    body = http_get(f"{ARXIV_ABS}{urllib.parse.quote(ident)}", SCRAPE_TIMEOUT)
    text = body.decode("utf-8", errors="replace")
    parser = AbsPageParser()
    parser.feed(text)
    title = collapse_ws(parser.meta.get("citation_title", ""))
    if not title:
        raise ValueError("no citation_title on the page")
    p = Paper()
    p.arxiv_id = base_id
    p.title = title
    # citation_author is "Surname, Given", which makes surname extraction exact.
    p.authors = parser.authors
    date = parser.meta.get("citation_date", "")
    if date:
        p.published = date.replace("/", "-")[:10]
    abstract = collapse_ws("".join(parser.abstract_parts))
    p.abstract = re.sub(r"^Abstract:?\s*", "", abstract, flags=re.I) or None
    # "Machine Learning (cs.LG); Machine Learning (stat.ML)" -- names come free here.
    subjects = collapse_ws("".join(parser.subjects_parts))
    subjects = re.sub(r"^Subjects:?\s*", "", subjects, flags=re.I)
    for chunk in subjects.split(";"):
        m = re.match(r"\s*(.+?)\s*\(([a-zA-Z\-]+(?:\.[A-Z]{2})?)\)\s*$", chunk)
        if m:
            name, code = m.group(1).strip(), m.group(2)
            if code not in p.categories:
                p.categories.append(code)
            p.category_names[code] = name
    p.primary = p.categories[0] if p.categories else None
    if want_version:
        p.version = want_version
    else:
        versions = re.findall(r"\[v(\d+)\]", text)
        if versions:
            p.version = str(max(int(v) for v in versions))
    p.provenance = "arxiv.org/abs"
    return p


def resolve_paper(base_id, want_version, cfg):
    """The three-source chain, announcing each fallback with its reason (3.6)."""
    attempts = []
    for label, fn in (
        ("arxiv.org/abs", lambda: scrape_abs(base_id, want_version)),
        ("export.arxiv.org/api/query", lambda: fetch_arxiv_api(base_id, want_version)),
        ("api.openalex.org", lambda: fetch_openalex_doi(base_id, want_version, cfg)),
    ):
        start = time.monotonic()
        try:
            paper = fn()
            if attempts:
                diag(f"metadata from {label}, after "
                     f"{plural(len(attempts), 'source')} failed")
            else:
                diag(f"metadata from {label}")
            return paper
        except Exception as exc:  # noqa: BLE001 - every failure means "try the next one"
            reason = describe_http_error(exc, time.monotonic() - start)
            attempts.append(f"{label} - {reason}")
            if label != "api.openalex.org":
                warn(f"{label} failed ({reason}); falling back")
    raise UserError(
        f"could not resolve {base_id} from any source. Tried:",
        2,
        details=attempts,
    )


# --------------------------------------------------------------------- title search

def openalex_search(query, cfg, relevance=False):
    """Two modes, because OpenAlex's default ranking is a poor fit for finding a paper
    you can already name.

    The default matches the title only. `search=` covers title, abstract and full text,
    and its relevance_score is weighted by citation count, so a query for an exact
    title returns highly cited surveys that merely mention the words. Measured on
    "There Will Be a Scientific Theory of Deep Learning": 1,036,186 matches, the paper
    itself absent from the first 400, while a title match returns 20 and ranks it first.

    `relevance=True` restores that broad search, which is the better tool when you half
    remember a paper rather than knowing its title.
    """
    if relevance:
        url = _openalex_url(OPENALEX_WORKS, cfg, search=query, per_page=25)
    else:
        # Commas separate filters and colons separate key from value, so a title
        # carrying either breaks the filter parser rather than returning nothing.
        cleaned = re.sub(r"[,:]", " ", query)
        cleaned = collapse_ws(cleaned)
        url = _openalex_url(
            OPENALEX_WORKS, cfg, filter=f"title.search:{cleaned}", per_page=25
        )
    body = http_get(url, OPENALEX_TIMEOUT, accept="application/json")
    d = json.loads(body)
    total = d.get("meta", {}).get("count", 0)
    out, seen = [], set()
    for w in d.get("results", []):
        doi = (w.get("ids", {}) or {}).get("doi", "") or ""
        m = re.search(r"10\.48550/arxiv\.([a-z\-]*\.?[A-Za-z]*/?\d{4}\.?\d{4,7})",
                      doi, re.I)
        arxiv_id = None
        if m:
            arxiv_id = m.group(1)
        else:
            for loc in w.get("locations", []) or []:
                landing = (loc or {}).get("landing_page_url") or ""
                lm = re.search(r"arxiv\.org/abs/([0-9]{4}\.[0-9]{4,5})", landing)
                if lm:
                    arxiv_id = lm.group(1)
                    break
        if not arxiv_id or arxiv_id in seen:
            continue
        seen.add(arxiv_id)
        authors = [
            a.get("author", {}).get("display_name", "")
            for a in w.get("authorships", [])[:1]
        ]
        out.append({
            "id": arxiv_id,
            "title": collapse_ws(w.get("title") or w.get("display_name") or ""),
            "year": w.get("publication_year"),
            "first": authors[0] if authors else "",
        })
    return out, total


def choose_candidate(query, cands, total, interactive, relevance=False):
    mode = "openalex relevance" if relevance else "openalex title match"
    if not cands:
        if relevance:
            raise UserError(f"no arXiv paper on openalex matched {query!r}")
        # Never fall through to the broad search silently: it is a different ranking
        # with different results, and a hidden mode switch is worse than a dead end.
        # A paper published in the last few weeks can also be fetchable by id while
        # absent from the search index entirely, which no query rewording fixes.
        raise UserError(
            f"no arXiv paper title matched {query!r}. Re-run with --relevance to "
            "search abstracts and full text too, or pass the arXiv id."
        )
    if len(cands) == 1:
        c = cands[0]
        diag(f"resolved {query!r} to arXiv:{c['id']} ({mode}, 1 arXiv hit)")
        return c["id"]
    diag(f"{query!r} matched {plural(len(cands), 'arXiv paper')} on openalex")
    rows = []
    for i, c in enumerate(cands[:9], 1):
        title = c["title"]
        if len(title) > COLUMN_CAP:
            title = title[: COLUMN_CAP - 3].rstrip() + "..."
        who = c["first"].split()[-1] if c["first"] else "unknown"
        rows.append(f"{i}) {title}")
        rows.append(f"   {who}, {c['year'] or 'n.d.'}, arXiv:{c['id']}")
    listing(
        f"Candidates ({mode}, {len(cands)} of {total} hits carry an arXiv id)",
        rows,
    )
    if not interactive:
        # A required choice, not a confirmation: the tool cannot infer which you meant,
        # so non-TTY is a missing required argument and exits 2 (2.3).
        raise UserError(
            f"{query!r} matched {plural(len(cands), 'paper')} and stdin is not a terminal"
        )
    shown = min(len(cands), 9)
    answer = ask(f"Select [1-{shown}] (Enter to cancel): ")
    if not answer:
        raise UserError("cancelled", 130)
    if not answer.isdigit() or not (1 <= int(answer) <= shown):
        raise UserError(f"not a choice between 1 and {shown}: {answer}")
    return cands[int(answer) - 1]["id"]


# ------------------------------------------------------------------ taxonomy / tags

TAXONOMY_H4 = re.compile(
    r"<h4>\s*([a-z\-]+(?:\.[A-Z]{2})?)\s*<span>\s*\(([^)]*)\)\s*</span>", re.I
)


def parse_taxonomy_html(text):
    """The page has 156 <h4> elements; one is the table header, which carries no
    parenthesised name and is excluded by the regex rather than by counting."""
    return {code: collapse_ws(name) for code, name in TAXONOMY_H4.findall(text)}


def load_taxonomy(cfg, refresh):
    max_age = cfg.get("taxonomy_max_age_days", DEFAULT_TAXONOMY_MAX_AGE_DAYS)
    if not refresh and TAXONOMY_CACHE.exists():
        try:
            age_days = (time.time() - TAXONOMY_CACHE.stat().st_mtime) / 86400
            cached = json.loads(TAXONOMY_CACHE.read_text(encoding="utf-8"))
            if isinstance(cached, dict) and cached and age_days <= max_age:
                return cached
        except (OSError, ValueError) as exc:
            warn(f"could not read the taxonomy cache: {exc}")
    try:
        body = http_get(ARXIV_TAXONOMY, SCRAPE_TIMEOUT)
        table = parse_taxonomy_html(body.decode("utf-8", errors="replace"))
        if len(table) < 50:
            raise ValueError(f"only {len(table)} categories parsed")
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        atomic_write_text(TAXONOMY_CACHE, json.dumps(table, indent=2, sort_keys=True) + "\n")
        vdiag(f"taxonomy refreshed: {len(table)} categories")
        return table
    except Exception as exc:  # noqa: BLE001
        if TAXONOMY_CACHE.exists():
            try:
                cached = json.loads(TAXONOMY_CACHE.read_text(encoding="utf-8"))
                if isinstance(cached, dict) and cached:
                    warn(f"could not refresh the arxiv taxonomy ({exc}); using the cache")
                    return cached
            except (OSError, ValueError):
                pass
        warn(f"could not fetch the arxiv taxonomy ({exc}); using the built-in table")
        return dict(VENDORED_TAXONOMY)


def existing_tags(dest: Path):
    counts = {}
    for md in dest.rglob("*.md"):
        if ".git" in md.parts or ".obsidian" in md.parts:
            continue
        try:
            head = md.read_text(encoding="utf-8", errors="replace")[:2000]
        except OSError:
            continue
        m = re.search(r"^tags:\s*(.*)$", head, re.M)
        if not m:
            continue
        for t in re.findall(r"[\w\-]+", m.group(1)):
            counts[t.lower()] = counts.get(t.lower(), 0) + 1
    return counts


def tags_for(paper, taxonomy, cfg, extra, replace, dest):
    if replace:
        tags = [slug(t) for t in replace.split(",") if t.strip()]
    else:
        overrides = cfg.get("tag_overrides", {}) or {}
        tags = []
        for code in paper.categories:
            name = paper.category_names.get(code) or taxonomy.get(code)
            if not name:
                warn(f"no taxonomy entry for {code}; skipping it as a tag")
                continue
            tag = slug(name)
            tag = overrides.get(tag, tag)
            if tag and tag not in tags:
                tags.append(tag)
    for t in extra or []:
        s = slug(t)
        if s and s not in tags:
            tags.append(s)
    if tags and dest:
        _warn_near_duplicate_tags(tags, dest)
    return tags


def _warn_near_duplicate_tags(tags, dest):
    """Flag a near-duplicate tag: one tag contains the other within three characters."""
    try:
        existing = existing_tags(dest)
    except OSError:
        return
    for t in tags:
        for other, n in existing.items():
            if other == t:
                continue
            a, b = sorted((t, other), key=len)
            if b == a + "s" or b == a + "es" or (a in b and len(b) - len(a) <= 3):
                warn(
                    f"tag {t} is a near-duplicate of {other} "
                    f"({plural(n, 'file')})"
                )
                break


# --------------------------------------------------------------------------- naming

def ascii_fold(text):
    out = []
    for ch in text or "":
        if ch in FOLD_EXTRA:
            out.append(FOLD_EXTRA[ch])
            continue
        decomposed = unicodedata.normalize("NFKD", ch)
        stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
        out.append(stripped)
    return "".join(out).encode("ascii", "ignore").decode("ascii")


def slug(stem):
    """Lowercase, hyphen-separated, ASCII, per conventions.md file naming.

    Same shape as tools/generate-source-sidecars.py:slug so the two tools cannot
    disagree about what a conforming filename looks like.
    """
    s = ascii_fold(stem or "")
    s = re.sub(r"\s*\(\d+\)\s*$", "", s)
    s = re.sub(r"([a-z])([A-Z][a-z])", r"\1-\2", s)
    s = re.sub(r"([a-z])([A-Z]{2,})", r"\1-\2", s)
    s = s.replace("_", "-").replace("&", "and")
    s = re.sub(r"[^A-Za-z0-9]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-").lower() or "untitled"


def surname_of(name):
    n = collapse_ws(name)
    if not n:
        return "unknown"
    if "," in n:  # "Katharopoulos, Angelos" from the abs page
        return slug(n.split(",")[0])
    tokens = [t for t in n.split() if t]
    tail = re.sub(r"[^A-Za-z]", "", tokens[-1]).lower() if tokens else ""
    if tail in CORPORATE_TAIL or len(tokens) < 2:
        return slug(n)
    while len(tokens) > 1 and re.sub(r"[^A-Za-z]", "", tokens[-1]).lower() in NAME_SUFFIXES:
        tokens.pop()
    surname = tokens[-1]
    if len(tokens) >= 2 and tokens[-2].lower() in NOBILIARY:
        surname = f"{tokens[-2]} {surname}"
    return slug(surname)


def title_slug(title, cap=TITLE_SLUG_CAP):
    head = title.split(":")[0] if ":" in (title or "") else (title or "")
    s = slug(head)
    if len(s) <= cap:
        return s
    cut = s[: cap + 1]
    if "-" in cut:
        cut = cut[: cut.rindex("-")]
    return cut.strip("-") or s[:cap].strip("-")


def basename_for(paper):
    year = (paper.published or "")[:4] or "n-d"
    first = paper.authors[0] if paper.authors else ""
    key = surname_of(first)
    if first and "," not in first:
        tokens = first.split()
        tail = re.sub(r"[^A-Za-z]", "", tokens[-1]).lower() if tokens else ""
        if tail in CORPORATE_TAIL:
            diag(f"first author {first!r} read as an organisation; "
                 "the citation key uses the whole name")
    return f"{key}-{year}-{title_slug(paper.title)}"


# ------------------------------------------------------------------------ rendering

MARKER_RE = re.compile(
    r"<!--\s*getpaper\s+(?P<ver>\S+)\s+arxiv=(?P<id>[^\s]+?)(?:v(?P<v>\d+))?"
    r"(?:\s+pdf-sha256=(?P<sha>[0-9a-f]+))?\s*-->"
)


def author_field(authors):
    if not authors:
        return ""
    # The abs page gives "Surname, Given"; the note shows the display order every
    # other source uses.
    first = authors[0]
    if "," in first:
        surname, given = (x.strip() for x in first.split(",", 1))
        first = f"{given} {surname}" if given else surname
    if len(authors) == 1:
        return first
    return f"{first} et al."


def render_note(paper, base, tags, sha, today, embed):
    cats = ", ".join(
        f"{c} ({paper.category_names.get(c) or c})" if paper.category_names.get(c) else c
        for c in paper.categories
    ) or "none recorded"
    title = paper.title.replace('"', "'")
    author = author_field(paper.authors).replace('"', "'")
    lines = [
        "---",
        "type: paper",
        f'title: "{title}"',
        f'source: "{paper.abs_url}"',
    ]
    if author:
        lines.append(f'author: "{author}"')
    if paper.published:
        lines.append(f"date_published: {paper.published}")
    lines += [
        f"date_ingested: {today}",
        "status: unprocessed",
        f"tags: [{', '.join(tags)}]",
        "---",
        "",
    ]
    if paper.abstract:
        lines += ["## Abstract", "", paper.abstract, ""]
    lines += [
        "## Source",
        "",
        "| | |",
        "|---|---|",
        f"| arXiv | [{paper.versioned_id}]({paper.abs_url}) |",
        f"| Categories | {cats} |",
        f"| PDF | [{paper.pdf_url.replace('https://', '')}]({paper.pdf_url}) |",
        "",
        embed,
        "",
        f"<!-- {APP} {__version__} arxiv={paper.versioned_id} pdf-sha256={sha} -->",
        "",
    ]
    return "\n".join(lines)


# ------------------------------------------------------------------------ ownership

def read_marker(md: Path):
    try:
        text = md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = MARKER_RE.search(text)
    if not m:
        return None
    return {
        "version": m.group("ver"),
        "arxiv_id": m.group("id"),
        "paper_version": m.group("v"),
        "sha": m.group("sha"),
    }


def find_existing(dest: Path, base_id):
    """Locate a note covering this paper by embedded metadata first, then by the id in
    source:. Never by filename (4.4) -- after the cleanup pass the hand-renamed notes
    carry exactly the name this tool would generate while not being its output."""
    papers = dest
    fallback = None
    for md in sorted(papers.rglob("*.md")):
        if md.name == ".index.md":
            continue
        marker = read_marker(md)
        if marker and marker["arxiv_id"] == base_id:
            return md, marker
        if fallback is None:
            try:
                head = md.read_text(encoding="utf-8", errors="replace")[:1500]
            except OSError:
                continue
            m = re.search(r"^source:\s*(.+)$", head, re.M)
            if m and base_id in m.group(1):
                fallback = md
    return fallback, None


def recorded_version(md: Path, marker):
    if marker and marker["paper_version"]:
        return marker["paper_version"]
    try:
        head = md.read_text(encoding="utf-8", errors="replace")[:1500]
    except OSError:
        return None
    m = re.search(r"^source:.*?v(\d+)\s*\"?\s*$", head, re.M)
    return m.group(1) if m else None


# ---------------------------------------------------------------------- write/verify

def download_pdf(url, timeout=60):
    body = http_get(url, timeout)
    if not body.startswith(b"%PDF-"):
        raise UserError(f"what came back from {url} is not a PDF", 1)
    return body


def head_size(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=SCRAPE_TIMEOUT) as resp:
            n = resp.headers.get("Content-Length")
            return int(n) if n else None
    except Exception:  # noqa: BLE001 - a missing size is not worth failing over
        return None


def verify_pair(md: Path, pdf: Path, embed, sha):
    failures = []
    if not md.is_file():
        failures.append(f"the note is missing: {md}")
    if not pdf.is_file():
        failures.append(f"the pdf is missing: {pdf}")
    if md.is_file():
        text = md.read_text(encoding="utf-8", errors="replace")
        if embed not in text:
            failures.append("the note does not embed its pdf")
        fm = text.split("---", 2)
        head = fm[1] if len(fm) > 2 else ""
        missing = [k for k in RAW_REQUIRED if not re.search(rf"^{k}:", head, re.M)]
        if missing:
            failures.append(f"frontmatter is missing: {', '.join(missing)}")
    if pdf.is_file():
        actual = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if actual != sha:
            failures.append("the pdf on disk does not match the recorded checksum")
    return failures


# ------------------------------------------------------------------------ field flow

BAD_FIELD = re.compile(r'[<>:"/\\|?*]|^\.|\.\.|^$')


def existing_fields(dest: Path):
    return sorted(
        d.name for d in dest.iterdir()
        if d.is_dir() and d.name != "attachments" and not d.name.startswith(".")
    )


def suggest_field(paper, cfg, taxonomy, fields):
    """A paper is filed under its primary arXiv category's official name, kebab-cased.

    Purely mechanical, so the same paper always lands in the same place and the folder
    means something checkable rather than a topic someone picked. `field_map` in the
    config is the only override; there is deliberately no "put it wherever the last one
    went" fallback, which would quietly misfile the first paper of a new category.
    """
    field_map = cfg.get("field_map", {}) or {}
    if paper.primary and paper.primary in field_map:
        return field_map[paper.primary], f"config field_map ({paper.primary})"
    if paper.primary:
        name = paper.category_names.get(paper.primary) or taxonomy.get(paper.primary)
        if name:
            candidate = slug(name)
            known = " (existing)" if candidate in fields else " (new folder)"
            return candidate, f"{paper.primary} ({name}){known}"
        warn(f"no taxonomy entry for {paper.primary}; cannot suggest a field")
    return None, None


def resolve_field(args, paper, cfg, taxonomy, dest, interactive):
    fields = existing_fields(dest)
    if args.field:
        f = args.field.strip()
        # An explicit value that fails validation is a hard error (3.5, 4.7), and the
        # check is against the candidate target, not the pattern list.
        if BAD_FIELD.search(f) or f != slug(f):
            raise UserError(
                f"not a conforming field name (lowercase, hyphenated, ascii): {args.field}"
            )
        return f, fields, None
    suggestion, why = suggest_field(paper, cfg, taxonomy, fields)
    if why:
        diag(f"field {suggestion} from {why}")
    if not interactive:
        return None, fields, suggestion
    listing(f"Field folders under {dest} ({plural(len(fields), 'existing folder')})",
            fields)
    default = f" [{suggestion}]" if suggestion else ""
    while True:
        answer = ask(f"Field{default}: ")
        # Enter or y accepts the suggestion; with none, y is a slip, not a folder name.
        if answer.lower() in ("", "y", "yes"):
            if suggestion:
                chosen = suggestion
                break
            if not answer:
                raise UserError("cancelled", 130)
            warn("no default available; type a folder name")
            continue
        chosen = answer
        break
    chosen = chosen.strip()
    if BAD_FIELD.search(chosen) or chosen != slug(chosen):
        raise UserError(f"not a conforming field name: {chosen}")
    return chosen, fields, suggestion


# ------------------------------------------------------------------------------ cli

class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Never dump the whole help on an unknown flag (1.13).
        print(f"usage: {APP} [options] [PAPER]", file=sys.stderr)
        print(f"{APP}: error: {message}", file=sys.stderr)
        print(f"Try '{APP} --help'.", file=sys.stderr)
        raise SystemExit(2)


def build_parser():
    p = Parser(
        prog=APP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Import an arXiv paper as a Markdown note in <dest>/<field>/ "
            "plus its PDF in <dest>/<field>/attachments/."
        ),
        epilog="""behaviour:
  With no PAPER, prints this help and exits 2. Without --field, prompts for the
  field folder, defaulting to the primary arxiv category (Enter or y accepts
  it); when stdin is not a terminal it prints the plan, writes nothing and
  exits 0. A title matching
  several papers is a required choice: at a terminal it prompts, otherwise it is
  an error. A title is matched against titles only; --relevance widens that to
  abstracts and full text. --dry-run outranks --yes. The destination comes
  from --dest, then $GETPAPER_DEST, then "dest" in the config file; with none
  of these set it refuses.

examples:
  getpaper 2006.16236                        import by id, prompting for the field
  getpaper "transformers are rnns"           match the title on openalex, then import
  getpaper "linear attention" --relevance    broader search when you half recall it
  getpaper 2006.16236 --update --dry-run     preview replacing it with a newer version
""",
    )
    p.add_argument("paper", metavar="PAPER", nargs="?",
                   help="arxiv id (2006.16236[v3]), an abs/pdf url, or a title to search")
    p.add_argument("--version", action="version",
                   version=f"{APP} {__version__} (python {sys.version.split()[0]})")
    p.add_argument("--dry-run", "-n", action="store_true",
                   help="report exactly what would be written; change nothing")
    p.add_argument("--yes", "-y", action="store_true",
                   help="answer yes to the create-folder confirmation, including when "
                        "stdin is not a terminal; it answers nothing else")
    p.add_argument("--non-interactive", action="store_true",
                   help="never prompt; an unresolved choice becomes an error")
    p.add_argument("--force", "-f", action="store_true",
                   help="overwrite a note or pdf getpaper did not create, or rewrite "
                        "one it did")
    p.add_argument("--update", action="store_true",
                   help="replace an imported note when arxiv has a newer version")
    p.add_argument("--relevance", action="store_true",
                   help="search abstracts and full text ranked by openalex relevance, "
                        "which is weighted by citation count, instead of matching the "
                        "title; use it when you half remember a paper")
    p.add_argument("--field", metavar="NAME",
                   help="field folder under the destination, skipping the field prompt; "
                        "defaults to the primary arxiv category's official name")
    p.add_argument("--tag", metavar="TAG", action="append",
                   help="an extra tag, added after the ones derived from the arxiv "
                        "categories (repeatable)")
    p.add_argument("--tags", metavar="LIST",
                   help="comma-separated tags replacing the derived ones entirely")
    p.add_argument("--dest", metavar="PATH",
                   help="papers root, overriding $GETPAPER_DEST and the config file")
    p.add_argument("--quiet", "-q", action="store_true",
                   help="suppress the result block; warnings and errors are unaffected")
    p.add_argument("--verbose", "-v", action="store_true",
                   help="show each http request and where every value came from")
    p.add_argument("--print-dest", action="store_true",
                   help="print the resolved destination folder and exit")
    p.add_argument("--list-fields", action="store_true",
                   help="print the existing field folder names and exit")
    p.add_argument("--refresh-taxonomy", action="store_true",
                   help="re-fetch the arxiv category table into the cache")
    return p


def run(args):
    global _QUIET, _VERBOSE
    _QUIET, _VERBOSE = args.quiet, args.verbose
    interactive = sys.stdin.isatty() and not args.non_interactive

    cfg = load_config()
    dest = resolve_dest(args, cfg)

    if args.print_dest:
        data(str(dest))
        return 0
    if args.list_fields:
        for f in existing_fields(dest):
            data(f)
        return 0
    if args.refresh_taxonomy:
        table = load_taxonomy(cfg, refresh=True)
        result(f"Refreshed the arXiv category table into {TAXONOMY_CACHE}",
               plural(len(table), "category", "categories"))
        return 0
    if not args.paper:
        raise UserError("no paper given. Try 'getpaper --help'.")

    kind, first, second = parse_target(args.paper)
    if kind == "title":
        cands, total = openalex_search(first, cfg, relevance=args.relevance)
        base_id = choose_candidate(first, cands, total, interactive, args.relevance)
        want_version = None
    else:
        if args.relevance:
            warn("--relevance only affects a title search; ignoring it for an id")
        base_id, want_version = first, second

    paper = resolve_paper(base_id, want_version, cfg)
    taxonomy = load_taxonomy(cfg, refresh=False)
    # Only the abs-page scrape supplies category names inline; the API and OpenAlex
    # give bare codes, so fill the gaps from the taxonomy before anything renders.
    for code in paper.categories:
        if code not in paper.category_names and code in taxonomy:
            paper.category_names[code] = taxonomy[code]
    tags = tags_for(paper, taxonomy, cfg, args.tag, args.tags, dest)
    base = basename_for(paper)
    embed = embed_for(base, cfg)

    # --- ownership and re-import, decided by embedded metadata and never by filename
    existing, marker = find_existing(dest, paper.arxiv_id)
    if existing:
        have = recorded_version(existing, marker)
        ours = marker is not None
        pdf_beside = existing.parent / "attachments" / f"{existing.stem}.pdf"
        if have and paper.version and have != paper.version:
            if not args.update:
                raise UserError(
                    f"arXiv:{paper.arxiv_id} is now v{paper.version}; the note records "
                    f"v{have}. Pass --update to replace it."
                )
            if not ours and not args.force:
                raise UserError(
                    f"{existing.relative_to(dest)} was not written by {APP}. "
                    "Pass --force as well to replace it."
                )
        elif not have and paper.version and ours is False and args.update:
            raise UserError(
                f"{existing.relative_to(dest)} covers arXiv:{paper.arxiv_id} but "
                "records no version. Pass --force as well to replace it."
            )
        elif not args.update and not args.force:
            if pdf_beside.is_file():
                result(
                    f"Already imported - {existing} is current "
                    f"(arXiv:{paper.versioned_id})"
                )
                return 0
            diag(f"{existing.relative_to(dest)} is current but has no pdf beside it")

    # --- field
    field, fields, suggestion = resolve_field(
        args, paper, cfg, taxonomy, dest, interactive
    )
    if field is None:
        plan_base = suggestion or "<field>"
        print(f"Would import arXiv:{paper.versioned_id} as:")
        print(f"  {dest / plan_base / (base + '.md')}")
        print(f"  {dest / plan_base / 'attachments' / (base + '.pdf')}")
        print("Nothing written - stdin is not a terminal. "
              f"Pass --field {plan_base} to proceed.")
        return 0

    field_dir = dest / field
    att_dir = field_dir / "attachments"
    md_path = field_dir / f"{base}.md"
    pdf_path = att_dir / f"{base}.pdf"

    # --- refuse to clobber a foreign file (4.4)
    for target in (md_path, pdf_path):
        if target.exists() and not args.force:
            if target.suffix == ".md":
                if read_marker(target) is None:
                    raise UserError(
                        f"{target.relative_to(dest)} exists and was not written by "
                        f"{APP}. Pass --force to replace it."
                    )
            elif existing is None or marker is None:
                raise UserError(
                    f"{target.relative_to(dest)} exists and was not written by "
                    f"{APP}. Pass --force to replace it."
                )

    size = head_size(paper.pdf_url)
    warn_mb = cfg.get("pdf_warn_mb", DEFAULT_PDF_WARN_MB)
    if size and size > warn_mb * 1024 * 1024:
        warn(f"{base}.pdf is {human_bytes(size)}; large binaries bloat the git history")

    new_folder = not field_dir.is_dir()
    if new_folder and not args.dry_run:
        # Report the full list, then confirm, then act -- never interleaved (4.1).
        diag(f"{field_dir} does not exist")
        listing("Will create", [
            f"{field}/",
            f"{field}/attachments/",
            f"{field}/{base}.md",
            f"{field}/attachments/{base}.pdf ({human_bytes(size)})",
        ])
        if args.yes:
            diag("creating the folder because --yes was given")
        elif not interactive:
            print(f"Would create {field_dir}/ and import 1 note and 1 PDF into it.")
            print("Nothing written - stdin is not a terminal. Pass --yes to proceed.")
            return 0
        elif not confirm("Create the folder and import? [y/N]: "):
            diag("nothing was created")
            return 130

    # === the only mutation gate: --dry-run is checked before any filesystem write,
    # === including mkdir, and it outranks --yes (4.2, 2.1).
    if args.dry_run:
        width = min(COLUMN_CAP, max(len(f"{base}.md"), len(f"attachments/{base}.pdf")) + 2)
        print(f"Would import arXiv:{paper.versioned_id} into {field_dir}/:")
        print(f"  {f'{base}.md':<{width}} {'new' if not md_path.exists() else 'replace'}")
        print(f"  {f'attachments/{base}.pdf':<{width}} "
              f"{'new' if not pdf_path.exists() else 'replace'}, {human_bytes(size)}")
        print(f"  type: paper, author: {author_field(paper.authors)}, "
              f"tags: {', '.join(tags) or 'none'}")
        if new_folder:
            print(f"  would create {field}/ and its attachments/")
        print("Nothing written (--dry-run).")
        return 0

    att_dir.mkdir(parents=True, exist_ok=True)

    payload = download_pdf(paper.pdf_url)
    sha = hashlib.sha256(payload).hexdigest()
    today = time.strftime("%Y-%m-%d")

    prior = pdf_path.read_bytes() if pdf_path.exists() else None
    atomic_write_bytes(pdf_path, payload)
    try:
        atomic_write_text(md_path, render_note(paper, base, tags, sha, today, embed))
    except Exception as exc:  # noqa: BLE001
        # PDF first, note second, with a rollback. The opposite order's failure state is
        # a note whose embed has no target -- a broken wikilink AND a broken embed that
        # no rollback can undo. This order's failure state is an orphan binary, which
        # the rollback removes.
        if prior is None:
            pdf_path.unlink(missing_ok=True)
        else:
            atomic_write_bytes(pdf_path, prior)
        warn(f"rolled back {base}.pdf; nothing was written")
        raise UserError(f"could not write the note: {exc}", 1)

    failures = verify_pair(md_path, pdf_path, embed, sha)
    if failures:
        raise UserError("the import verified wrong:", 1, details=failures)

    details = [
        f"arXiv:{paper.versioned_id}, {plural(len(paper.authors), 'author')}"
        + (f", published {paper.published}" if paper.published else ""),
        f"attachments/{base}.pdf, {human_bytes(len(payload))}",
        f"tags: {', '.join(tags) or 'none'}",
        f"metadata from {paper.provenance}",
    ]
    result(f"Imported {md_path}", *details)
    return 0


def main():
    args = build_parser().parse_args()
    try:
        return run(args)
    except UserError as exc:
        print(f"{APP}: {exc}", file=sys.stderr)
        for d in exc.details:
            print(f"  {d}", file=sys.stderr)
        return exc.code
    except KeyboardInterrupt:
        print(f"{APP}: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
