#!/usr/bin/env python3
"""Build the guide JSON that the `guide` tool serves in the CLI, the desktop
MCP server and the cloud gateway.

The guide is cut from the Markdown in docs/. A section starts at a marker
line placed right before a heading:

    <!-- guide: id=tool-search audience=desktop,gateway title="search tool" -->
    ## search

and runs until the next marker or the end of the file. `<!-- guide: skip -->`
ends a section without starting one. Text before a file's first marker is not
part of the guide. A marker reusing an earlier id appends to that section.

audience: any of cli, desktop, gateway; `all` and `mcp` (desktop + gateway)
are shorthands. title defaults to the heading text.

Inside a section, text for some audiences only sits between two lines:

    <!-- only: cli -->
    linkly search "query" --limit 10
    <!-- only: mcp -->
    search({ query: "query", limit: 10 })
    <!-- only: end -->

`<!-- only: ... -->` takes the same audience names; each such line ends the
previous block and `<!-- only: end -->` returns to text for everyone. Not in
docs/app-guide.md, which the desktop app's chat also reads as it is.

Outputs, in --out (default dist/guide):
  guide-cli.json, guide-desktop.json, guide-gateway.json
  guide-cases.json   expected answers for a fixed set of calls; every
                     implementation of the tool must reproduce them exactly

This file is also the reference implementation of the tool's three answers
(overview, search, read). The Rust (CLI, desktop) and TypeScript (gateway)
ports are checked against guide-cases.json, so change the rules here first.

Usage:
  scripts/build-guide.py [--version X.Y.Z] [--out DIR] [--check]
  --check validates and builds without writing any file.
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AUDIENCES = ("cli", "desktop", "gateway")
SHORTHANDS = {"all": AUDIENCES, "mcp": ("desktop", "gateway")}

# Source files in table-of-contents order, with the group each one fills.
SOURCES = (
    ("docs/basics.md", "Basics"),
    ("docs/search-strategies.md", "Search strategies"),
    ("docs/mcp-tools-reference.md", "Reference"),
    ("docs/cli-reference.md", "CLI commands"),
    ("docs/pages-home.md", "Pages homepage"),
    ("docs/troubleshooting.md", "Troubleshooting"),
    ("docs/app-guide.md", "Desktop app"),
)

# Per-audience introduction placed above the table of contents.
OVERVIEW_FILES = {a: f"docs/overview.{a}.md" for a in AUDIENCES}

# Fixed phrases of the tool's answers. {id} and {query} are filled in.
STRINGS = {
    "cli": {
        "read_hint": "Print a section with `linkly guide <id>`.",
        "no_match": 'No guide section matches "{query}". Contents:',
        "unknown_id": 'No guide section has the id "{id}". Contents:',
    },
    "mcp": {
        "read_hint": 'Read a section with guide read="<id>".',
        "no_match": 'No guide section matches "{query}". Contents:',
        "unknown_id": 'No guide section has the id "{id}". Contents:',
    },
}

# Readers of the guide see sections, not files: point at a section id (or
# `{{a|b}}`) instead of naming one of these.
SOURCE_FILES = ("SKILL.md",) + tuple(os.path.basename(rel) for rel, _ in SOURCES) + (
    "cli-reference.md",
    "guide.md",
)

# `{{a|b}}` in the text: the first of these section ids that the audience has.
ALTERNATIVES = re.compile(r"\{\{([a-z0-9|-]+)\}\}")
BACKTICKED = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*)(-\*)?`")

MAX_SECTION_BYTES = 16 * 1024
MAX_OVERVIEW_BYTES = 3 * 1024
SEARCH_LIMIT = 5
HIT_LINES = 3
HIT_LINE_CHARS = 160
MAX_TERMS = 10

MARKER = re.compile(r"^<!-- guide: (.*) -->$")
ONLY = re.compile(r"^<!-- only: (.*) -->$")
# Read as it is by the desktop app's chat, which knows nothing of `only` blocks.
NO_ONLY_BLOCKS = ("docs/app-guide.md",)
ATTR = re.compile(r'(\w+)=("([^"]*)"|\S+)')
HEADING = re.compile(r"^(#{1,6}) (.*)$")
ID_FORMAT = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class BuildError(Exception):
    pass


def parse_marker(text, where):
    if text.strip() == "skip":
        return None
    attrs = {}
    for m in ATTR.finditer(text):
        attrs[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(2)
    unknown = set(attrs) - {"id", "audience", "title"}
    if unknown:
        raise BuildError(f"{where}: unknown marker attribute {sorted(unknown)}")
    if "id" not in attrs or "audience" not in attrs:
        raise BuildError(f"{where}: marker needs id and audience")
    if not ID_FORMAT.match(attrs["id"]):
        raise BuildError(f"{where}: bad id {attrs['id']!r}")
    audience = parse_audiences(attrs["audience"], where)
    return {"id": attrs["id"], "audience": [a for a in AUDIENCES if a in audience], "title": attrs.get("title")}


def strip_anchor_links(text):
    # [label](file.md#anchor) and [label](#anchor) -> label: headings are not
    # anchors once the files are cut into sections.
    return re.sub(r"\[([^\]]+)\]\((?:[\w./-]*\.md)?#[^)]*\)", r"\1", text)


def parse_audiences(text, where):
    audience = []
    for part in text.split(","):
        for a in SHORTHANDS.get(part.strip(), (part.strip(),)):
            if a not in AUDIENCES:
                raise BuildError(f"{where}: unknown audience {part.strip()!r}")
            if a not in audience:
                audience.append(a)
    return audience


def select_audience_text(text, audience, where):
    """The text with the `<!-- only: ... -->` blocks for other audiences left out."""
    out = []
    keep = True
    in_block = False
    in_code = False
    had_block = False
    for line in text.split("\n"):
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else ONLY.match(line)
        if m:
            if m.group(1).strip() == "end":
                if not in_block:
                    raise BuildError(f"{where}: `only: end` without a block")
                keep, in_block = True, False
            else:
                keep, in_block = audience in parse_audiences(m.group(1), where), True
                had_block = True
            continue
        if keep:
            out.append(line)
    if in_block:
        raise BuildError(f"{where}: `only` block not closed with `<!-- only: end -->`")
    if not had_block:
        return text
    # A dropped block leaves the blank lines around it: one is enough.
    return re.sub(r"\n{3,}", "\n\n", "\n".join(tidy(out)))


def resolve_references(section, audience, mine, everywhere):
    """The body as `audience` reads it: `only` blocks for other audiences left
    out, `{{a|b}}` alternatives turned into a section it has. Fails on a
    reference to a section it lacks."""
    text = select_audience_text(section["body"], audience, f"section {section['id']}")

    def pick(m):
        for ref in m.group(1).split("|"):
            if ref in mine:
                return f"`{ref}`"
        raise BuildError(f"section {section['id']} ({audience}): none of {m.group(1)} is in this guide")

    text = ALTERNATIVES.sub(pick, text)
    for m in BACKTICKED.finditer(text):
        name, wildcard = m.group(1), m.group(2)
        if wildcard:
            if not any(i.startswith(name + "-") for i in mine):
                raise BuildError(f"section {section['id']} ({audience}): no `{name}-*` sections in this guide")
        elif name in everywhere and name not in mine:
            raise BuildError(f"section {section['id']} ({audience}): `{name}` is not in this guide")
    return text


def shift_headings(lines, delta):
    out = []
    in_code = False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m and delta:
            level = max(2, len(m.group(1)) - delta)
            line = "#" * level + " " + m.group(2)
        out.append(line)
    return out


def tidy(lines):
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def collect_sections():
    sections = []
    by_id = {}
    for rel, group in SOURCES:
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        current = None
        in_code = False
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("```"):
                in_code = not in_code
            if not in_code and rel in NO_ONLY_BLOCKS and ONLY.match(line):
                raise BuildError(f"{rel}:{i + 1}: no `only` blocks here; the desktop app's chat reads this file as it is")
            m = None if in_code else MARKER.match(line)
            if not m:
                if current is not None:
                    current["_lines"].append(line)
                i += 1
                continue
            where = f"{rel}:{i + 1}"
            marker = parse_marker(m.group(1), where)
            if marker is None:
                current = None
                i += 1
                continue
            heading = HEADING.match(lines[i + 1]) if i + 1 < len(lines) else None
            if not heading:
                raise BuildError(f"{where}: a marker must sit right above a heading")
            level = len(heading.group(1))
            if marker["id"] in by_id:
                current = by_id[marker["id"]]
                if marker["audience"] != current["audience"]:
                    raise BuildError(f"{where}: {marker['id']} reused with a different audience")
                # A continuation keeps its heading, one level below the section title.
                current["_lines"].append("")
                current["_lines"].extend(shift_headings([lines[i + 1]], max(0, level - 2)))
                current["_delta"] = max(0, level - 2)
            else:
                title = marker["title"] or re.sub(r"^\d+\.\s+", "", heading.group(2)).strip()
                current = {
                    "id": marker["id"],
                    "audience": marker["audience"],
                    "group": group,
                    "title": title,
                    "_lines": [],
                    "_delta": max(0, level - 2),
                }
                by_id[marker["id"]] = current
                sections.append(current)
            current.setdefault("_chunks", []).append((len(current["_lines"]), current["_delta"]))
            i += 2
        if in_code:
            raise BuildError(f"{rel}: unclosed code fence")

    for s in sections:
        lines = s.pop("_lines")
        chunks = s.pop("_chunks")
        s.pop("_delta")
        out = []
        bounds = [start for start, _ in chunks] + [len(lines)]
        for (start, delta), end in zip(chunks, bounds[1:]):
            out.extend(shift_headings(lines[start:end], delta))
        body = "\n".join(tidy(out))
        s["body"] = strip_anchor_links(body)
    return sections


def validate(sections):
    for s in sections:
        if "<!-- guide:" in s["body"]:
            raise BuildError(f"section {s['id']} contains a marker inside a code block")


def validate_body(s):
    """Checks on a section as one audience reads it."""
    size = len(s["body"].encode("utf-8"))
    if size > MAX_SECTION_BYTES:
        raise BuildError(f"section {s['id']} is {size} bytes (max {MAX_SECTION_BYTES}); split it")
    if not s["body"]:
        raise BuildError(f"section {s['id']} is empty")
    leftover = re.findall(r"[\w/-]+\.md\b", s["body"])
    leftover = [x for x in leftover if x.split("/")[-1] in SOURCE_FILES]
    if leftover:
        raise BuildError(f"section {s['id']} names a source file, not a section id: {leftover}")


def strings_for(audience):
    return STRINGS["cli" if audience == "cli" else "mcp"]


def toc(sections):
    # Ids only: with titles the contents alone outgrow the overview's budget.
    # Titles come back with every search hit and every read.
    groups = []
    for s in sections:
        if not groups or groups[-1][0] != s["group"]:
            groups.append((s["group"], []))
        groups[-1][1].append(f"`{s['id']}`")
    out = ["## Contents", ""]
    out.extend(f"- {name}: {', '.join(ids)}" for name, ids in groups)
    return "\n".join(out)


def build_guide(sections, audience, version):
    everywhere = {s["id"] for s in sections}
    ids = {s["id"] for s in sections if audience in s["audience"]}
    mine = [
        {**s, "body": resolve_references(s, audience, ids, everywhere)}
        for s in sections
        if audience in s["audience"]
    ]
    for s in mine:
        validate_body(s)
    with open(os.path.join(ROOT, OVERVIEW_FILES[audience]), encoding="utf-8") as f:
        intro = f.read().strip()
    contents = toc(mine)
    overview = intro + "\n\n" + contents
    size = len(overview.encode("utf-8"))
    if size > MAX_OVERVIEW_BYTES:
        raise BuildError(f"{audience} overview is {size} bytes (max {MAX_OVERVIEW_BYTES})")
    return {
        "schema": 1,
        "version": version,
        "audience": audience,
        "overview": overview,
        "toc": contents,
        "strings": strings_for(audience),
        "sections": [
            {k: s[k] for k in ("id", "audience", "group", "title", "body")} for s in mine
        ],
    }


# ---------------------------------------------------------------------------
# Reference implementation of the tool's answers. Ports must match exactly.
#
# Whitespace is exactly the characters in WS, everywhere below: the runtimes'
# own notions of whitespace disagree on a few characters (U+FEFF, U+0085,
# U+001C-U+001F), which would make the same query answer differently.
#
# Terms: the query split on whitespace, lowercased, duplicates dropped, at most
# MAX_TERMS. Matching is substring, case-insensitive, no word segmentation.
# Score per term: 3 when it occurs in "<id> <title>", else 1 when in the body.
# Sections with a score above 0, highest first, ties in guide order; the first
# SEARCH_LIMIT. Hit lines: non-blank body lines containing at least one term,
# ranked by the number of distinct terms (ties: earlier line first), the first
# HIT_LINES of them printed in line order, trimmed, cut to HIT_LINE_CHARS
# characters (Unicode code points) with "…" appended when cut. L<n> is the
# 1-based line number within the body.
# ---------------------------------------------------------------------------


WS = " \t\n\r\f\v\u00a0\u3000"
WS_RUN = re.compile("[" + re.escape(WS) + "]+")


def ws_trim(s):
    return s.strip(WS)


def query_terms(query):
    terms = []
    for t in WS_RUN.split(query.lower()):
        if not t:
            continue
        if t not in terms:
            terms.append(t)
    return terms[:MAX_TERMS]


def answer_overview(guide):
    return guide["overview"]


def answer_read(guide, section_id):
    """Returns (text, is_error)."""
    for s in guide["sections"]:
        if s["id"] == section_id:
            return f"# {s['title']}\n\n{s['body']}", False
    return guide["strings"]["unknown_id"].replace("{id}", section_id) + "\n\n" + guide["toc"], True


def cut(line):
    line = ws_trim(line)
    if len(line) > HIT_LINE_CHARS:
        return line[:HIT_LINE_CHARS] + "…"
    return line


def answer_search(guide, query):
    terms = query_terms(query)
    if not terms:
        return answer_overview(guide)
    scored = []
    for order, s in enumerate(guide["sections"]):
        head = (s["id"] + " " + s["title"]).lower()
        body = s["body"].lower()
        score = 0
        for t in terms:
            if t in head:
                score += 3
            elif t in body:
                score += 1
        if score:
            scored.append((-score, order, s))
    if not scored:
        return guide["strings"]["no_match"].replace("{query}", ws_trim(query)) + "\n\n" + guide["toc"]
    scored.sort(key=lambda x: (x[0], x[1]))
    hits = scored[:SEARCH_LIMIT]
    out = [f'{len(hits)} of {len(scored)} guide sections match "{ws_trim(query)}":']
    for _, _, s in hits:
        out.append("")
        out.append(f"## `{s['id']}` {s['title']}")
        ranked = []
        for n, line in enumerate(s["body"].split("\n"), start=1):
            if not ws_trim(line):
                continue
            low = line.lower()
            count = sum(1 for t in terms if t in low)
            if count:
                ranked.append((-count, n, line))
        ranked.sort(key=lambda x: (x[0], x[1]))
        for _, n, line in sorted(ranked[:HIT_LINES], key=lambda x: x[1]):
            out.append(f"L{n}: {cut(line)}")
    out.append("")
    out.append(guide["strings"]["read_hint"])
    return "\n".join(out)


# Calls whose answers are pinned in guide-cases.json.
CASE_QUERIES = (
    "search",
    "time filter",
    "SEARCH time",
    "  doctor   connection  ",
    "cloud library",
    "搜索",
    "403",
    "nothing-should-match-this-xyz",
    "note_save version conflict",
    "OCR transcript",
    "a b c d e f g h i j k l",
    "time\u3000filter",
    "\u00a0search\u00a0",
    "time\u0085filter",
    "\ufeffsearch",
    "Σ ΣΑΣ İstanbul",
    "$& $1 $$",
)


def answer_guide(guide, args):
    """The tool call: a non-blank `read` (trimmed) wins over `search`; neither
    gives the overview. `null` counts as absent. Returns (text, is_error)."""
    read = args.get("read")
    read = ws_trim(read) if isinstance(read, str) else ""
    if read:
        return answer_read(guide, read)
    if isinstance(args.get("search"), str):
        return answer_search(guide, args["search"]), False
    return answer_overview(guide), False


def build_cases(guides):
    cases = []
    for audience, guide in guides.items():
        calls = [{}, {"search": None, "read": None}, {"search": "   "}, {"read": ""}]
        calls += [{"search": q} for q in CASE_QUERIES]
        calls += [{"read": s["id"]} for s in guide["sections"][:3] + guide["sections"][-1:]]
        first = guide["sections"][0]["id"]
        calls += [
            {"read": f"  {first} "},
            {"read": f"\u00a0{first}\u3000"},
            {"read": f"\ufeff{first}"},
            {"read": "no-such-section"},
            {"read": "$&"},
            {"search": "search", "read": first},
            {"search": "search", "read": "  "},
        ]
        for args in calls:
            text, err = answer_guide(guide, args)
            cases.append({"audience": audience, "args": args, "text": text, "is_error": err})
    return {"schema": 1, "cases": cases}


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", default="0.0.0-dev")
    p.add_argument("--out", default=os.path.join(ROOT, "dist", "guide"))
    p.add_argument("--check", action="store_true")
    args = p.parse_args()

    try:
        sections = collect_sections()
        validate(sections)
        guides = {a: build_guide(sections, a, args.version) for a in AUDIENCES}
    except BuildError as e:
        print(f"build-guide: {e}", file=sys.stderr)
        return 1

    cases = build_cases(guides)
    for a, g in guides.items():
        size = sum(len(s["body"].encode("utf-8")) for s in g["sections"])
        print(f"{a:8} {len(g['sections']):3} sections, {size // 1024} KB, overview {len(g['overview'].encode('utf-8'))} B")
    if args.check:
        # Serialize everything once so an unwritable value still fails here.
        for data in [*guides.values(), cases]:
            json.dumps(data, ensure_ascii=False)
        print("ok")
        return 0

    os.makedirs(args.out, exist_ok=True)
    for a, g in guides.items():
        write_json(os.path.join(args.out, f"guide-{a}.json"), g)
    write_json(os.path.join(args.out, "guide-cases.json"), cases)
    print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
