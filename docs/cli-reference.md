<!-- guide: id=cli-install audience=cli title="CLI overview and installation" -->
# Linkly AI CLI Reference

Command-line interface for Linkly AI — search your local documents (and, over `--remote`, your linked cloud libraries) from the terminal.

The CLI connects to the Linkly AI desktop app's MCP server (locally or over LAN), or to the `mcp.linkly.ai` cloud gateway via `--remote`, giving fast access to indexed documents without leaving the terminal. `linkly pages` goes to the gateway by itself and needs no desktop app.

## Prerequisites

For **local** documents, the **Linkly AI desktop app** must be running with its MCP server enabled (the CLI auto-discovers it via `~/.linkly/port`). Use LAN mode (`--lan` with a saved LAN token, or `--endpoint` + `--token`) or Remote mode (`--remote`, after `linkly auth login`) to connect over the network. Linked **cloud** libraries reached via `--remote` do not require the desktop to be online — see below.

Remote mode reaches both your local libraries and your linked cloud libraries through the `mcp.linkly.ai` gateway. Linked cloud libraries are served even when the desktop tunnel is disconnected; local / default-scope calls additionally need the desktop online and its tunnel connected. Reaching **local** content over the tunnel is a Pro feature; an account that uses it for the first time can try it on one computer for 7 days. After that those calls fail on a Free plan with `Tool error: Remote access has expired …`, while linked cloud libraries stay available on all plans.

## Installation

See the [CLI installation guide](https://linkly.ai/docs/en/use-cli) for platform-specific instructions.

## Commands

<!-- guide: id=cli-list-libraries audience=cli -->
### list-libraries — List knowledge libraries

```bash
linkly list-libraries
```

Lists all knowledge libraries with document counts. Over `--remote` this includes both local libraries and linked cloud libraries (`cloud://<owner>/<slug>`), and it shows which of the user's computers are online: `local://<device>/all` is everything on one, `local://<device>/<id>` one of its libraries. Pass either as `--library`. It shows what is searchable right now — a cloud library that is not linked yet is not listed. There is no CLI subcommand for discovering or linking cloud libraries; over `linkly mcp --remote` the bridge exposes the gateway's `library_search` / `library_link` tools for that (the bridge's own `guide` tool describes them).

| Option   | Description                            |
| -------- | -------------------------------------- |
| `--json` | Output structured JSON (global option) |

<!-- guide: id=cli-explore audience=cli -->
### explore — Overview of indexed documents

```bash
linkly explore [OPTIONS]
```

Get a bird's-eye overview of all indexed documents or a specific library. Returns document type distribution, directory structure with file counts and median word counts, and top keywords with source attribution.

| Option             | Description                                                                                                                                                                                                                  |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--library <name>` | Restrict overview to one library: a local name / `local://<id>`. Over `--remote` also `local://<device>/<name>`, `local://<device>/all` (everything on one computer) and `cloud://<owner>/<slug>`. Omit = all local content. |
| `--json`           | Output structured JSON (global option)                                                                                                                                                                                       |

Examples:

```bash
linkly explore
linkly explore --library my-research
```

<!-- guide: id=cli-analyze audience=cli -->
### analyze — Count and measure the indexed files

```bash
linkly analyze [OPTIONS]
```

Count and measure the indexed files: how many, how big, how old, by type, folder and time, duplicates, the most common words and the topics they form. The answer is always JSON, computed from the index on each call; no document is opened. With no option it returns the summary alone. Local files only; a Desktop without the tool answers `Unknown tool`.

| Option                     | Description                                                                                                                                           |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--sections <list>`        | Comma-separated groups: `types`, `folders`, `time`, `content`, `keywords`, `duplicates`, `names`, `agents`, `collections`, `index`, `usage`, or `all` |
| `--library <name>`         | Restrict to one local library: a name or `local://<id>`. Over `--remote` also `local://<device>/<name>` or `local://<device>/all`                     |
| `--path <dir>`             | Restrict to the files under this directory and its subfolders (absolute path)                                                                         |
| `--doc-types <list>`       | Comma-separated document types, e.g. `pdf,md,image`                                                                                                   |
| `--modified-after <date>`  | Only files modified at or after this ISO 8601 date or datetime (UTC)                                                                                  |
| `--modified-before <date>` | Only files modified at or before this ISO 8601 date or datetime (UTC)                                                                                 |
| `--limit <N>`              | Entries per ranked list (default: 10, max: 50)                                                                                                        |

Examples:

```bash
linkly analyze
linkly analyze --sections types,folders
linkly analyze --sections duplicates --path /Users/me/Documents
linkly analyze --sections all --limit 20
```

<!-- guide: id=cli-find-paths audience=cli -->
### find-paths — Locate folder paths

```bash
linkly find-paths --patterns <keywords> [OPTIONS]
```

Locate real folder paths in the indexed documents by fuzzy keyword matching on the file path. Returns top folder candidates with file counts so you can pick a `--path-glob` for a follow-up `linkly search` call.

| Option              | Description                                                                                                                                                                                                         |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--patterns <list>` | Keywords (comma-separated) to substring-match against file paths. Multiple keywords are OR-matched — pass cross-language or spelling variants in a single call.                                                     |
| `--library <name>`  | Restrict to one library: a local name / `local://<id>`. Over `--remote` also `local://<device>/<name>`, `local://<device>/all` (everything on one computer) and `cloud://<owner>/<slug>`. Omit = all local content. |
| `--limit <N>`       | Maximum folder candidates, 1–50 (default: 10)                                                                                                                                                                       |
| `--json`            | Output structured JSON (global option)                                                                                                                                                                              |

Examples:

```bash
linkly find-paths --patterns WeChat,微信,wxid
linkly find-paths --patterns Notion,notion --library my-knowledge --limit 5
linkly find-paths --patterns Slack --json
```

**When to use:** The user names a container by a fuzzy or cross-language word ("in my WeChat files", "在我的 Notion 笔记里") and you don't yet know the on-disk path. The tool returns folder candidates — take a distinctive segment of one of them (often the leaf name) and pass it to `linkly search --path-glob "*<segment>*"`. To scope to a whole folder, the JSON output's `path_glob` field is a ready-to-use value (already glob-quoted, so a folder name with `* ? [` still matches literally) — copy it verbatim.

**When NOT to use:** Pure content queries (use `search` directly); file-type filters (use `search --type pdf` — `--path-glob` is path-pattern matching, not file-type filtering).

**Aggregation note:** This is a "find folders" tool. Files whose patterns only match the filename segment (not any directory segment) are silently dropped. If you get zero folders despite expecting matches, fall back to `linkly search` directly without `--path-glob`.

<!-- guide: id=cli-search audience=cli -->
### search — Search indexed documents

```bash
linkly search <QUERY> [OPTIONS]
```

| Option                    | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `<QUERY>`                 | A complete natural-language question (in both languages when the document may be in another one); an exact identifier, code or error message as is (required)                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `--limit <N>`             | Maximum results, 1–50 (default: 20)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `--type <types>`          | Filter by document type name, comma-separated — `pdf`, `md`, `xlsx`, `csv`, `docx`, `txt`, `pptx`, `doc`, `rtf`, `epub`, `html`, `eml`, `mbox`, `image`, `audio`, `video` (e.g. `pdf,md`). Type name, not extension.                                                                                                                                                                                                                                                                                                                                                                                                  |
| `--library <name>`        | Restrict search to one library: a local name / `local://<id>`. Over `--remote` also `local://<device>/<name>`, `local://<device>/all` (everything on one computer) and `cloud://<owner>/<slug>` (cloud must be the two-segment `owner/slug` form). Omit = all local content.                                                                                                                                                                                                                                                                                                                                          |
| `--path-glob <pat>`       | Glob **substring-matched** against the file path (no leading/trailing `*` needed). `*` matches any chars including `/`, `?` one char. Full dir path `/Users/me/notes/` scopes to that dir. When unknown, run `find-paths` first.                                                                                                                                                                                                                                                                                                                                                                                      |
| `--modified-after <iso>`  | Inclusive lower bound on modification time (ISO 8601 UTC; bare date or RFC 3339)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `--modified-before <iso>` | Inclusive upper bound on modification time (same format as `--modified-after`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `--time-sort <mode>`      | Reorder by modification time: `newest`, `oldest`, or `default`. `default` and omitting the flag are equivalent — both keep relevance order.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `--scope <scope>`         | `folder` (default) searches all indexed content, the user's clip annotations included; `notes` restricts results to the user's local Markdown card notes and **ignores `--path-glob` and `--library`** (a computer it names still counts); `annotations` matches only the text of the user's own clip annotations (highlights, notes and comments made in the clip reader) and returns only annotated documents — keyword-only, the other filters still apply (`--library` only for a local library; a `cloud://` library with this scope is rejected), and a field-qualified clause such as `content:x` is rejected. |
| `--tags <tags>`           | Comma-separated note tags; returns only documents carrying **all** of them (AND). Leading `#` is stripped and ASCII lowercased. Most useful with `--scope notes`.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `--json`                  | Output structured JSON (global option)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |

Examples:

```bash
linkly search "machine learning"
linkly search "API design" --limit 5
linkly search "notes" --type pdf,md,docx
linkly search "deep learning" --library my-research
linkly search "design tokens" --remote --library "cloud://blueeon/design-system"
linkly search "report" --path-glob "*2024*"
linkly search "Q3 report" --modified-after 2024-07-01 --modified-before 2024-09-30
linkly search "weekly retro" --time-sort newest --limit 5
linkly search "standup recording" --type audio,video
linkly search "quarterly planning" --scope notes
linkly search "meeting" --scope notes --tags work
linkly search "doubt disagree unsourced" --scope annotations --time-sort newest
linkly search "budget" --json
```

Read the `[meta] now=<iso>` footer (Markdown output) or top-level `_meta.now` (JSON output) of any tool response to compute relative dates ("last 7 days", "after July 1, 2024", "in 2024") rather than guessing the current date.

**Annotation hits:** the default scope searches the user's clip annotations alongside the body. A hit that came from them is marked in front of its snippet — `(in annotations)`, or `(in content and annotations)` when the body matched too; with `--json` each result carries `matched_in` (`"content"` and/or `"annotations"`). `--scope annotations` answers "which articles did I have doubts about?" — only the user's own words are matched, so only annotated documents come back. Not the same as `--scope notes`, which is the Markdown card notes.

**Document IDs:** each search result's `doc_id` is an opaque string — pass it verbatim to `outline` / `grep` / `read`, never reshape or fabricate it. Local documents look like `local://<integer>` (older desktops return a bare integer, still accepted), over `--remote` like `local://<device>/<integer>`, which works only with `--remote`; cloud documents look like `cloud://<owner>/<slug>/<root-hash>/<path>`.

<!-- guide: id=cli-outline audience=cli -->
### outline — Get document outlines

```bash
linkly outline <IDS>...
```

| Option           | Description                                                                                         |
| ---------------- | --------------------------------------------------------------------------------------------------- |
| `<IDS>...`       | One or more document IDs from search (required). Pass `-` to read the IDs from stdin, one per line. |
| `--expand <ids>` | Node IDs to expand, comma-separated (e.g. `2,3.1`); others collapse, omit to auto-fit               |
| `--json`         | Output structured JSON (global option)                                                              |

Examples:

```bash
linkly outline 1044
linkly outline 1044 591 302
linkly outline 1044 --expand 2,3.1
linkly outline 1044 --json
```

<!-- guide: id=cli-grep audience=cli -->
### grep — Locate specific lines within a document by regex

```bash
linkly grep <PATTERN> <DOC_IDS>... [OPTIONS]
```

| Option               | Description                                                                                              |
| -------------------- | -------------------------------------------------------------------------------------------------------- |
| `<PATTERN>`          | Regular expression pattern (required)                                                                    |
| `<DOC_IDS>...`       | One or more document IDs to search within (required). Pass `-` to read the IDs from stdin, one per line. |
| `-C, --context`      | Lines of context before and after each match                                                             |
| `-B, --before`       | Lines of context before each match                                                                       |
| `-A, --after`        | Lines of context after each match                                                                        |
| `-i`                 | Case-insensitive matching                                                                                |
| `--mode`             | Output mode: `content` or `count`                                                                        |
| `--limit`            | Maximum matches, 1–100 (default: 20)                                                                     |
| `--offset`           | Number of matches to skip for pagination (default: 0)                                                    |
| `--fuzzy-whitespace` | Fuzzy whitespace matching: `true`/`false`, omit for auto (PDF on, others off)                            |
| `--json`             | Output structured JSON (global option)                                                                   |

Examples:

```bash
linkly grep "useState" 456
linkly grep "error|warning" 1044 -C 3
linkly grep "TODO" 591 -i --mode count
linkly grep "function\s+\w+" 1044 -A 5 --json
```

<!-- guide: id=cli-read audience=cli -->
### read — Read document content

```bash
linkly read <IDS>... [OPTIONS]
```

| Option                     | Description                                                                                                                                                                                                                                                                                                                                                             |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `<IDS>...`                 | One or more document IDs from search (required). Pass `-` to read the IDs from stdin, one per line.                                                                                                                                                                                                                                                                     |
| `--offset <N>`             | Starting line number, 1-based                                                                                                                                                                                                                                                                                                                                           |
| `--limit <N>`              | Number of lines to read, max 500                                                                                                                                                                                                                                                                                                                                        |
| `--image-text <detail>`    | Detail for the referenced-images block: `none` (mapping only), `abstract` (default — plus excerpt and word count), `full` (plus inline OCR text; 2000 chars per image, 20000 total, over-budget images degrade to `abstract`). Cloud documents never inline full text — `full` degrades to `abstract` with a per-image pointer.                                         |
| `--annotations-offset <N>` | 0-based offset into the document's user annotations (highlights, notes and comments made in the clip reader), default 0. The "User annotations" block follows the content on the first page (`--offset 1`) and whenever this flag is given; it pages independently of the lines, 20 per call. Pair it with `--limit 1` to page annotations without re-reading the body. |
| `--image <ID>`             | ID of an image inside the document, as its placeholder `[Image p3-1]` shows it. Saves that image to a file and prints `Image saved to: <path>` (`image_file` with `--json`), with any text printed in it. Takes exactly one document ID; local documents only.                                                                                                          |
| `--json`                   | Output structured JSON (global option)                                                                                                                                                                                                                                                                                                                                  |

Examples:

```bash
linkly read 1044
linkly read 1044 --offset 50 --limit 100
linkly read 1044 --image-text full
linkly read 1044 --annotations-offset 20 --limit 1
linkly read 1044 --image p3-1
linkly read 1044 --json
```

**User annotations:** a Markdown clip the user has highlighted, noted or commented comes back with a `## User annotations (a-b of N)` block after the content — one line per item, `21. [note, L42] "quoted passage" — what the user wrote`, `[highlight, L58] "…"`, `[comment] …`, `[note, lost] "…" — …` for an anchor that no longer resolves; `L<n>` is the body line. When the block ends with `N more annotations; call read with annotations_offset=K`, run `linkly read <ID> --annotations-offset K --limit 1` for the next page. The quoted passage is the source's words; the text after `—` is the user's — keep them apart when you summarize. With `--json` the page is the top-level `annotations` object (`shown`, `total`, `has_more`, `next_annotations_offset`).

**Images inside a scanned PDF** appear in its text as `[Image p3-1]` (page 3, first image). `linkly read <ID> --image p3-1` saves that image to a file under your user cache directory and prints `Image saved to: <path>` (`image_file` with `--json`) along with any text printed in it; when the image is withheld, the `Image:` line says why and no file is written. To hand an image document itself to the model, use the MCP `read` tool with `include_image=true` (the `linkly mcp` bridge forwards it, and `image` too).

<!-- guide: id=cli-list audience=cli -->
### list — Enumerate a container

```bash
linkly list --scope folder --path <DIR> [OPTIONS]
linkly list --scope library --library <REF> [OPTIONS]
linkly list --scope notes [OPTIONS]
```

Lists and paginates the contents of a container. Does **no** full-text matching and applies no ranking — reach for it when the user names a container, and for `search` when they name a topic. To find notes by content use `linkly search --scope notes`.

Three scopes: `folder` (a disk directory, or every watched root when `--path` is omitted), `library` (one library — `local://<id>`, a plain name, or over `--remote` `local://<device>/<name>` and `cloud://owner/slug`), and `notes` (the local Markdown card notes). **Requires Desktop 0.11.0+** for `folder` / `library`; on a local or LAN connection an older Desktop makes the CLI bail with a version error naming what is missing.

| Option                     | Description                                                                                                                                                                                                       |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--scope <scope>`          | **Required.** `folder`, `library`, or `notes`. Validated by the desktop rather than the CLI, so scopes added by a newer desktop work without upgrading the CLI.                                                   |
| `--library <ref>`          | Which library to list. **Required with `--scope library`**. On the other scopes only `local://<device>/all` is accepted, over `--remote`: the computer to look on. See `linkly list-libraries`.                   |
| `--path <dir>`             | Directory to list. Absolute for `--scope folder` and for a local library; a **relative** prefix from the library root for a cloud library. An address, not a glob — run `linkly find-paths` if the name is fuzzy. |
| `--type <types>`           | Comma-separated document types (`pdf,md,docx,…`). `folder` / `library` only.                                                                                                                                      |
| `--modified-after <date>`  | Inclusive lower bound on file modification time (ISO 8601 UTC). `folder` / `library` only.                                                                                                                        |
| `--modified-before <date>` | Inclusive upper bound, same format. `folder` / `library` only.                                                                                                                                                    |
| `--tags <tags>`            | Comma-separated tags; returns only items carrying **all** of them (AND). `notes` only.                                                                                                                            |
| `--limit <N>`              | Maximum items (default 50, max 200; capped at 50 while snippets are on)                                                                                                                                           |
| `--offset <N>`             | Pagination offset in sort order (default 0). Use `has_more` to decide whether to fetch the next page.                                                                                                             |
| `--sort <order>`           | `recent` (default, newest first), `oldest`, or `name` (basename A → Z). Cloud libraries reject `name`.                                                                                                            |
| `--snippet`                | Attach per-item snippets where the scope defaults to off (`folder` / `library`, taken from the indexed abstract). Caps `--limit` at 50.                                                                           |
| `--no-snippet`             | Omit per-item snippets; allows limits above 50. This is the notes-side counterpart, where snippets are on by default.                                                                                             |
| `--json`                   | Output structured JSON (global option). The CLI prints Markdown for **every** scope unless this is set — the MCP tool's JSON-by-default for notes does not apply here.                                            |

Examples:

```bash
linkly list --scope folder --path /Users/me/Documents/reports
linkly list --scope folder --path /Users/me/notes --type md --modified-after 2026-01-01
linkly list --scope folder --limit 200 --no-snippet          # every watched root
linkly list --scope library --library my-research --snippet
linkly list --scope library --library cloud://alice/handbook --path guides/ --remote
linkly list --scope notes
linkly list --scope notes --tags project,urgent
linkly list --scope notes --sort name --limit 100 --no-snippet
```

`--sort` chooses which slice survives `--limit`, so it is a correctness choice, not cosmetics: with `has_more` true you are holding the newest / oldest / A→Z head, never a random sample.

A `folder` or local `library` listing given an explicit `--path` may also point at that directory's README (`README.md` → `README.txt` → `index.md` → `_index.md` → `<foldername>.md`, agent instruction files excluded). It is a pointer, not the content — `linkly read` it only when the folder's purpose actually matters.

Note listings carry `available_tags` — the tags actually in use across all notes (top 50 by usage). Reuse those values rather than inventing new ones. Each note item also carries `note_id` and `version`, which together are the handle needed by `note-save --mode edit`; a note written moments ago shows up with `indexed: false` and a null `doc_id` until indexing catches up.

<!-- guide: id=cli-note-save audience=cli -->
### note-save — Create or rewrite a note

```bash
linkly note-save --mode create --content "..." [--tags <tags>]
linkly note-save --mode edit --note-id <id> --base-version <version> --tags <tags> --content "..."

# Long bodies are easier to pipe in than to quote:
some-command | linkly note-save --mode create --content - --tags research
```

**Apart from `pages` (Linkly AI Pages, below), this is the only write command.** It creates or rewrites one of the user's local Markdown notes.

With `--remote` the write still lands on the Desktop machine — the tunnel forwards to it, and notes are never stored in the cloud. So `note-save --remote` needs that Desktop online (which over the tunnel also means Pro or the free trial), and there is no cloud library to target or to fall back on when it is offline. With several computers online, a new note goes to the default one, and an edit to the one the note is on. No command deletes notes; deletion is user-only in the app UI.

| Option                  | Description                                                                                                                                                                        |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--mode <mode>`         | **Required.** `create` writes a new note; `edit` rewrites an existing one. `edit` requires `--note-id` and `--base-version`.                                                       |
| `--content <markdown>`  | **Required.** Body without YAML front matter. Restricted Markdown subset — see below. Pass `-` to read the body from stdin, which avoids shell-quoting a long note.                |
| `--note-id <id>`        | The note's id, from `linkly list --scope notes`. Required for `edit`; on `create` an already-existing id is rejected as `NOTE_DUPLICATE_ID`.                                       |
| `--base-version <hash>` | The note's current version (sha256 of the raw file), from `linkly list --scope notes`. Required for `edit`. A stale value returns `NOTE_VERSION_CONFLICT` with the actual version. |
| `--tags <tags>`         | Comma-separated. Optional on both modes; only **adds** tags (the server appends the missing `#tokens` to the body). Remove a tag by deleting its `#token` from the content.        |

**Content whitelist.** Allowed: paragraphs, line breaks, bold, strikethrough, ordered and unordered lists, plain text. Rejected with `NOTE_INVALID_INPUT`: headings, italics, blockquotes, inline code, code blocks, links, images, raw HTML, thematic breaks, tables, task lists, footnotes. Inline `#tags` in the body **are** the note's tags — the body is the source of truth; remove a tag by deleting its `#token` from the content. Write a literal `#` that must not become a tag (issue numbers and the like) as `\#114`.

**Tag policy.** Do not add tags on your own initiative; pass only tags the user explicitly asked for.

**Never write YAML front matter** — the server owns all metadata (`note_id`, timestamps, source, tags).

Error codes: `NOTE_INVALID_INPUT`, `NOTE_NOT_FOUND`, `NOTE_DUPLICATE_ID`, `NOTE_VERSION_CONFLICT`, `NOTE_OUTSIDE_ROOT`, `NOTE_PARSE_ERROR`, `NOTE_IO_ERROR`.

<!-- guide: id=cli-pages audience=cli -->
### pages — Publish a file as a web page (Linkly AI Pages)

```bash
linkly pages setup                        # once per account; shows the details and confirms nothing by itself
linkly pages save --file-path /Users/me/reports/q3-growth.html --description "Q3 growth review"
linkly pages list
linkly pages update --url https://alicia.linklyai.page/q3-growth --access public
linkly pages update --url https://alicia.linklyai.page/q3-growth --access password    # Pro; prints the password
linkly pages update --url https://alicia.linklyai.page/q3-growth --reset-password     # a new password
linkly pages delete --url https://alicia.linklyai.page/q3-growth
linkly pages save --url https://alicia.linklyai.page/ --file-path index.html   # the homepage: public, ask first
linkly pages delete --url https://alicia.linklyai.page/                        # back to the default homepage
```

The `pages` tool on the command line: it publishes a file or text as a Linkly AI Page (`https://<address>.linklyai.page/<path>`), and gets, updates, lists or deletes the user's Pages. The subcommands are the tool's actions (`save`, `list`, `get`, `update`, `delete`, `setup`) and the flags its parameters; get, update and delete need `--url`. Except for `setup` and a save that uploads, of a file or of HTML text over 16 MiB (below), the answer is printed as it comes. When to use it and what to tell the user: `pages`.

A `save` with `--file-path` also sends the file to the upload address its answer gives, and prints the upload's `message`: `Published: …`, `Updated: …` when it replaced the content of a Page that was already live, or `Not applied: …` when a newer version went live first; `--json` prints the whole answer: `outcome` (`published` or `superseded`), `url`, `open_url`, `manage_url`, `access`, `message` and, for a file with local images, `images` (below); `status` is `success`, as for every command that calls a tool. HTML text over 16 MiB given with `--content` is saved the same way, as a `.html` file would be, up to the account's limit for one. A relative path is taken from the current directory; the CLI sends the file straight to the upload address, which must start with `https://api.linkly.ai/v1/uploads/upl_`. Two cases end with an error. When `--access` meets a Page found by the same file, nothing is sent and the Page keeps its content and access, because a save never changes access: the error names the Page and who can open it; run the save again without `--access`, or change access with `linkly pages update` first. When the upload fails, the error says why and, for a file, repeats the save's answer, and, when another try can work, how to send the file or text again (the same save; for a new Page with `--url <url>` and without `--access`, so that no second Page is made; for a new Page saved with `--path`, the same save as it was, which checks the address again). A failed upload does not prove that nothing went live, since the answer can be lost on its way back after the file arrived: check with `linkly pages get --url <url>` before saying so.

**Images** (CLI 1.4.0+): before a Markdown or HTML file, the CLI uploads the local images it references — `![](…)` in Markdown; `<img src>`, `<img srcset>` and `<source srcset>` in HTML — when they are PNG, JPEG, GIF, WebP or SVG files in the file's folder or below it. An image that is a symbolic link does not count; remote images and `data:` URLs are left as they are. The file and its images go together only when they fit the upload: at most 50 image files, and the size limit the upload has for all of them; over that, the file goes alone. After the upload's `message`, a line says what happened to them: `Images: 4 uploaded; 2 not uploaded:`, then each reference that did not go and why (outside the file's folder, not found, not a supported image, or written in a way Linkly AI Pages cannot use), or `Images: not uploaded, over the limit of 50 images and 8 MB in all.` With `--json`, `images` gives `uploaded` (image files sent), `not_uploaded` (`[{ "ref", "reason" }]`, `reason` being `outside_folder`, `not_found`, `unsupported_format` or `unsupported_reference`) and `over_limit`. An image that cannot go does not stop the file. If an image fails to upload, or changes while it is being sent, the file is not sent either: the error says why and how to send it again, as for any failed upload above.

**Homepage:** `--url` also takes the homepage's address, `https://<address>.linklyai.page/`. `save --file-path index.html` replaces the default homepage with that HTML file and the images it references, as for an HTML Page; the homepage is public, so ask the user first (how to write one: `pages-home`). `update --title` / `--description` changes its name (1–50 characters) and introduction (up to 300); `--access` and `--reset-password` are refused there, since the homepage is always public. `delete` brings the default homepage back, and `get` shows its settings. A file that is not HTML is refused: a homepage is one HTML file with its styles and scripts inside.

`linkly pages setup` shows what setting up Linkly AI Pages means: the author name, the address and the terms. At a terminal it then asks; otherwise, and with `--json`, it confirms nothing. Show the details to the user, and only after they agree run `linkly pages setup --confirm <username>` (with `--json`, `next_step` says the same). The address is the username. For another address, or when the username cannot be one (`address_on_web`: another account has it, or it is not a form an address takes), the user finishes setup at `https://linkly.ai/dashboard/pages/setup`, the link the error gives.

**Account and connection** (CLI 1.2.0+): `pages` goes straight to the cloud gateway with the account signed in to the CLI (`linkly auth login`, or `LINKLY_API_KEY`), and works with the desktop app closed. Without a sign-in it fails and says so; it never uses the Desktop's account. `--lan` and `--endpoint` are refused. A file saved again updates the Page made from the same absolute path on this computer (outside temporary folders), also when it was published through the Desktop, as long as the account is the same; for this the CLI reads the Desktop's device id from its settings file and nothing else, or keeps an id of its own when there is no Desktop. With `--remote` there is no such matching: pass `--url`. CLI 1.1.1 and older go through the Desktop unless `--remote` is given. "Linkly AI Pages is not available for this account" is final: tell the user and don't retry.

| Option                            | Description                                                                                                                 |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `--file-path <path>`              | save: the file to publish and upload (Markdown, HTML, PDF, PNG, JPEG, GIF, WebP, SVG); may be a relative path. A Markdown or HTML file's local images go with it (CLI 1.4.0+) |
| `--content <text>`                | save: the Markdown or HTML text itself, instead of a file; `-` reads it from stdin. Needs `--content-type`. Markdown stops at 16 MiB; HTML over 16 MiB is uploaded as a `.html` file would be, its link made from `--title` or its own `<title>` (CLI 1.4.0+) |
| `--content-type <type>`           | save with `--content`: `markdown` or `html`                                                                                 |
| `--title <title>`                 | save, update: the Page title; with `--content`, a new Page's link is made from it                                                                                                |
| `--description <text>`            | save, update: one sentence about the Page                                                                                   |
| `--access <access>`               | `private` (the default for a new Page) or `public`; update also takes `password` (Pro and above) and prints the password. save sets it only on a new Page, never with `--url` |
| `--reset-password`                | update: replace the password of a password Page and print the new one; the old one stops working. Needs CLI 1.2.0+ |
| `--url <url>`                     | Link of one of the user's Pages, or the homepage's address (`https://<address>.linklyai.page/`). Required for get, update and delete; with save it names the Page (or the homepage) to replace |
| `--path <path>`                   | save: the new Page's address, such as `docs/guide/install`, chosen by the user (`pages`). A taken one is refused with a free suggestion. With `--url`, or a file that updates its Page, it must be that Page's address |
| `--confirm <username>`            | setup: set up Linkly AI Pages, only after the user saw the details and agreed. Needs CLI 1.2.0+                 |
| `--limit <n>` / `--offset <n>`    | list: how many Pages to return (default 20, max 100) / how many to skip                                                     |

<!-- guide: id=cli-doctor audience=cli title="status and doctor: check and diagnose connections" -->
### status — Check connection status

```bash
linkly status
linkly status --json
```

Shows CLI version, app version, MCP endpoint, indexed document count, and index status.

### doctor — Diagnose connection issues

```bash
linkly doctor            # all connections this machine can use, grouped
linkly doctor --remote   # one connection only
linkly doctor --lan
linkly doctor --endpoint http://192.168.1.100:60606/mcp --token <token>
linkly doctor --json
```

Without a flag, `doctor` checks every connection at once and reports them in groups: the local desktop always, the remote gateway and the LAN desktop when credentials for them are saved (otherwise the group says "not configured" and how to set it up). It exits 0 when at least one connection works — e.g. no desktop on this machine but a working `--remote` is a healthy setup. With a flag it checks only that connection, in the same grouped format, and the exit code reflects only that one.

Checks per connection:

- **Local**: Port file → HTTP connectivity → App status → MCP round-trip
- **LAN**: Credentials → HTTP connectivity → Auth token → App status → MCP round-trip
- **Remote**: Credentials → Server reachability → Auth → Tunnel status → MCP round-trip

`--json` returns `{"status": "ok"|"warning"|"error", "groups": [{"mode": "local"|"remote"|"lan", "configured": bool, "status": "ok"|"warning"|"error"|"not_configured", "checks": [...], …}]}` with or without a flag; with a flag the earlier single-connection fields (`mode`, `checks`, `issues`, `hard_failures`, `warnings`, `advice`) are also kept at the top level. Use `doctor` as the first step when troubleshooting any connection problem.

<!-- guide: id=cli-mcp audience=cli -->
### mcp — Run as MCP stdio bridge

```bash
linkly mcp
linkly mcp --remote   # bridge through the cloud gateway (local + cloud libraries)
                      # --remote also advertises the gateway's cloud-only tools
                      # library_search / library_link; the local bridge never does
```

Runs the CLI as a stdio MCP server for integration with Claude Desktop, Cursor, or other MCP clients. Tool calls are forwarded to the upstream chosen below, except `pages`, which goes to the cloud gateway in either mode with the account signed in to the CLI (CLI 1.2.0+). Without a sign-in `pages` is not listed; restart the bridge after signing in.

**Choose the upstream deliberately, because it decides what the MCP client can reach:**

- default (no flag) — the local desktop. Local content only; `cloud://` references are rejected.
- `--remote` — the `mcp.linkly.ai` gateway. Reaches local content (through the desktop tunnel) **and** linked cloud libraries. Requires signing in first with `linkly auth login`.

There is no LAN bridge: `linkly mcp --endpoint` exits with an error. An MCP client on another machine should bridge with `--remote`, or the user can configure it to connect to the desktop's LAN HTTP endpoint directly (URL plus `Authorization: Bearer <token>` header, from the desktop app's Agent usage → View MCP connection settings) — the user writes that token into the config themselves, never through the chat.

Claude Desktop configuration (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "linkly-ai": {
      "command": "linkly",
      "args": ["mcp"]
    }
  }
}
```

<!-- guide: id=cli-auth audience=cli -->
### auth — Manage credentials

```bash
linkly auth login                                                   # remote: sign in through the browser
linkly auth login --no-wait --json                                  # agents, step 1: get the link
linkly auth login --wait --json                                     # agents, step 2: finish after approval
linkly auth set-key <API_KEY>                                       # remote, by the user in their own terminal only
linkly auth set-key <LAN_TOKEN> --lan --endpoint http://192.168.1.100:60606  # LAN, by the user only
linkly auth status
linkly auth logout                                                  # remote (same as --remote)
linkly auth logout --lan
```

| Command                                  | Description                                                                                                                                                               |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `login`                                  | Sign in through the browser: prints a one-time link and confirmation code, then saves a newly issued API key for `--remote` and `pages` (see below)                                   |
| `set-key <key>`                          | Save an API key from the linkly.ai dashboard (format: `lkai_<32-char hex>`, 37 chars total) to `~/.linkly/credentials.json` for `--remote`                                |
| `set-key <token> --lan --endpoint <url>` | Save the LAN address and token (both from the desktop app's Agent usage → View MCP connection settings) for `--lan`. Not checked against the desktop — run `doctor --lan` |
| `status`                                 | Show which key is in use, whether it is valid, the account's plan, and the saved LAN connection (token masked)                                                            |
| `logout [--lan]`                         | Remove the stored API key (revoking it on the server if `login` issued it), or with `--lan` the saved LAN connection. The other one is kept                               |

The remote key and the LAN connection are stored side by side; saving or removing one never touches the other.

**`set-key` is for people, not agents.** An agent signs in with `login --no-wait` / `--wait` and never asks for, receives, or types a key or LAN token: whatever passes through the conversation goes to the model provider and the chat logs. If a user pastes one into the chat, don't use it; tell them to revoke it (linkly.ai → Security → API Keys, or regenerate the LAN token in the desktop app).

**`login` for agents.** The link works on any device, so a user can authorize from their phone while the CLI runs on a server. Split the login so the link reaches the user before anything blocks, and run both steps in the same environment and config directory:

```bash
linkly auth login --no-wait --json
# {"status":"pending","url":"https://linkly.ai/cli/auth?code=ABCD-EFGH","user_code":"ABCD-EFGH","expires_in":600}
# → send the user url and user_code, then wait for their reply
linkly auth login --wait --json
# {"status":"ok","account":"user@example.com","plan":"pro","key_preview":"lkai_…3f9a"}
```

| Option             | Effect                                                                                    |
| ------------------ | ----------------------------------------------------------------------------------------- |
| `--no-wait`        | Start and return the link immediately                                                     |
| `--wait`           | Finish the pending login; repeatable while the link (10 minutes) is valid                 |
| `--timeout <secs>` | Stop this wait after `secs` (default 300 with `--wait`; plain `login` waits until expiry) |
| `--restart`        | Discard a pending login and start a new one                                               |
| `--no-browser`     | Only print the link                                                                       |

Failures in `--json` mode are `{"status":"error","code":…,"message":…}`; the codes are `timeout`, `expired`, `denied`, `no_pending_login`, `login_in_progress`, `already_logged_in`, `network` — see `cli-auth-fixes` for what to do with each. A successful login proves the account only: check reach with `linkly doctor --remote` (local content needs Pro or the free trial, and the desktop online; linked cloud libraries work on any plan).

**`LINKLY_CONFIG_DIR`** moves `credentials.json` and the pending login out of `~/.linkly`. One directory holds one account: an agent serving several users gives each user their own directory. Desktop discovery (`~/.linkly/port`) is not affected. **`LINKLY_API_KEY`**, set by the user, goes before the saved key.

<!-- guide: id=cli-completions audience=cli title="completions and self-update" -->
### completions — Shell completion script

```bash
linkly completions <SHELL>
```

Prints a completion script to stdout. Supported shells: `bash`, `zsh`, `fish`, `powershell`, `elvish`.

| Shell      | Install                                                             |
| ---------- | ------------------------------------------------------------------- |
| bash       | `linkly completions bash > /usr/local/etc/bash_completion.d/linkly` |
| zsh        | `linkly completions zsh > "${fpath[1]}/_linkly"`                    |
| fish       | `linkly completions fish > ~/.config/fish/completions/linkly.fish`  |
| powershell | `linkly completions powershell \| Out-String \| Invoke-Expression`  |
| elvish     | `linkly completions elvish > ~/.config/elvish/lib/linkly.elv`       |

Open a new shell afterwards. For zsh, `compinit` must already be running (it is under oh-my-zsh); a bare zsh needs `autoload -Uz compinit && compinit` in `~/.zshrc` first.

The script is **static**: it completes subcommands, flags, and fixed value sets (`--image-text`, `--mode`, `--sort`, `--time-sort`). It never starts a process or contacts the desktop app, so it can't stall your prompt and works with Linkly AI closed. Values that are open-ended — `--scope`, `--library`, `--tags`, document IDs — complete to nothing rather than falling back to filenames.

### self-update — Update CLI

```bash
linkly self-update
```

<!-- guide: id=cli-connections audience=cli title="Connection options (local, LAN, remote)" -->
## Connection Options

`--lan`, `--endpoint` and `--token` are available on the document commands (`search`, `grep`, `outline`, `read`, `list`, `note-save`, `list-libraries`, `explore`, `find-paths`) plus `status` and `doctor`. `--remote` is available on those same commands, on `pages` and on `mcp`. Without `--lan` or `--remote` the CLI only ever talks to the desktop on this machine — a saved LAN connection is never used implicitly. `pages` is the exception: it always goes to the cloud gateway (see above).

| Flag               | Scope  | Description                                                                                                                                                                                 |
| ------------------ | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--lan`            | LAN    | Connect to the LAN desktop saved by `auth set-key <token> --lan --endpoint <url>` (conflicts with `--remote` and `--endpoint`)                                                              |
| `--endpoint <url>` | LAN    | Connect to a specific MCP endpoint (e.g. `http://192.168.1.100:60606/mcp`), requires `--token`; ignores the saved LAN connection                                                            |
| `--token <token>`  | LAN    | Bearer token for LAN authentication (required with `--endpoint`, conflicts with `--remote`). For the user at a terminal; agents use the saved `--lan` connection and never handle the token |
| `--remote`         | Remote | Connect via `https://mcp.linkly.ai` — reaches local + linked cloud libraries (cloud works even when the desktop tunnel is down); requires `auth login` (conflicts with `--endpoint`)        |

`--remote` changes **how you reach your Desktop**, not where the data lives: the gateway forwards to that machine over the tunnel. Linked cloud libraries are the one exception — the gateway serves those itself, so they stay available while the Desktop is offline. Notes are the opposite extreme: they exist only on the Desktop, so `list --scope notes` and `note-save` over `--remote` fail outright when it is unreachable, with nothing to retry against.

**Several computers online:** each `--remote` command looks on one of them, the default one or the one that `--library` or an id names. `linkly list-libraries --remote` shows them and what to pass:

```bash
linkly search "budget" --remote                                             # the default one
linkly search "budget" --remote --library local://win-3c4d5e6f/all          # everything on another one
linkly list --scope notes --remote --library local://win-3c4d5e6f/all       # its notes
linkly read local://win-3c4d5e6f/42 --remote                                # an id names its computer
```

If the user did not name a computer, search the others too before you say it was not found. The user chooses the default one in the web dashboard.

<!-- guide: id=cli-exit-codes audience=cli title="Exit codes" -->
## Exit Codes

By default the CLI keeps the conventional two-value contract:

| Code | Meaning                      |
| ---- | ---------------------------- |
| `0`  | The command ran successfully |
| `1`  | The command failed           |

Note that "ran successfully" includes finding nothing — a search with no hits still exits `0`.

### `--exit-code`

Pass `--exit-code` (a global flag) to tell "found nothing" apart from "failed":

| Code | Meaning                                                                        |
| ---- | ------------------------------------------------------------------------------ |
| `0`  | The command ran and produced at least one result                               |
| `1`  | The command ran successfully but found nothing (no search hits, no matches)    |
| `2`  | The command failed (connection, authentication, invalid arguments, tool error) |

```bash
# Only runs the second command when there really was a hit:
linkly search "quarterly report" --exit-code && open-report

# Tell "nothing found" apart from "Linkly is broken":
linkly search "$q" --exit-code
case $? in
  0) echo "found" ;;
  1) echo "nothing matched" ;;
  2) echo "linkly failed" ;;
esac
```

The flag is opt-in because it changes what `1` means: without it, `1` is "failed" (the historical behaviour existing scripts test for); with it, `1` is "matched nothing" and failures move to `2`.

**Applies to** `search`, `grep`, `find-paths` and `list` — the commands that can legitimately match nothing. Every other command exits `0` on success either way.

<!-- guide: id=cli-global-options audience=cli title="Global options" -->
## Global Options

| Flag              | Description                                                                        |
| ----------------- | ---------------------------------------------------------------------------------- |
| `--json`          | Output in structured JSON format (useful for scripting)                            |
| `--exit-code`     | Distinguish "no results" (`1`) from "failed" (`2`) — see [Exit Codes](#exit-codes) |
| `--client <name>` | Name the calling application — see [Naming yourself](#naming-yourself)             |
| `-V, --version`   | Print version                                                                      |
| `-h, --help`      | Print help                                                                         |

### Naming yourself

Desktop keeps a local access log of every call so the user can see which AI applications read their documents. `--client` is what gives a call a name there.

```bash
linkly search "budget report" --client claude-code
linkly mcp --client cursor
```

**Agents should pass it on every call**, including in the `linkly mcp` command line they are configured with. Without it the entry shows only where the call came from — local, LAN or remote — and the user cannot tell one agent from another.

It is a label, not a credential: it grants nothing, is never checked against anything, and never changes what the call can reach. That is also why it cannot be required — someone typing commands in a terminal should not have to name themselves.

Printable ASCII, up to 64 characters. A value outside that is ignored rather than rejected, so a bad name never fails a call; it just leaves the entry unnamed.

<!-- guide: id=cli-json-output audience=cli title="JSON output format" -->
## JSON Output Format

`--json` is a global option that can be placed before or after the subcommand. The CLI wraps MCP server responses with a `status` field.

**search:**

```json
{
  "status": "success",
  "query": "machine learning",
  "total": 10,
  "results": [{ "doc_id": "1044", "title": "...", "relevance": 0.85, "matched_in": ["content"], "matched_by": "keyword", ... }]
}
```

**outline:**

```json
{
  "status": "success",
  "documents": [{ "doc_id": "1044", "title": "...", "outline_text": "...", ... }]
}
```

**grep:**

```json
{
  "status": "success",
  "pattern": "useState",
  "total_matches": 5,
  "total_documents": 1,
  "results": [{ "doc_id": "456", "title": "...", "match_count": 5, "matches": [...] }]
}
```

**read:**

```json
{
  "status": "success",
  "doc_id": "1044",
  "title": "...",
  "content": "...",
  "total_lines": 84,
  "shown_from": 1,
  "shown_to": 50,
  "annotations": { "shown": [...], "total": 47, "has_more": true, "next_annotations_offset": 20 }
}
```

`annotations` is present only when the document carries user annotations or `--annotations-offset` was given.

**Error:**

```json
{
  "status": "error",
  "message": "error description"
}
```

Protocol errors from the cloud gateway (bad arguments, an unknown cloud library) also carry a JSON-RPC `code` and a `data` object with `reason` and `guidance` for recovery:

```json
{
  "status": "error",
  "code": -32002,
  "message": "Cloud library not found for search.",
  "data": {
    "reason": "…",
    "guidance": [
      "Call list_libraries to see which cloud libraries this account can search right now."
    ]
  }
}
```

When the request was fine but something on your side blocked it — desktop offline, no desktop paired, the tunnel needs Pro, a timeout — the error has no `code`: `message` starts with `Tool error:` and holds the full explanation, including what to do.

<!-- guide: id=cli-shell-tips audience=cli title="Shell composition tips" -->
## Shell Composition Tips

`read`, `outline` and `grep` all take **several document IDs**, and `-` reads the IDs from stdin (one per line). So a `search` result feeds straight into the next command — no shell loop.

**Outline everything a search found:**

```bash
linkly search "architecture" --json | jq -r '.results[].doc_id' | linkly outline -
```

**Chain search → grep for two-stage filtering:**

```bash
# First narrow by semantics, then filter by exact keyword
linkly search "deployment" --json \
  | jq -r '.results[].doc_id' \
  | linkly grep "docker|kubernetes" -
```

**Aggregate into a file:**

```bash
linkly search "API design" --json | jq -r '.results[].doc_id' \
  | linkly outline - > combined-outlines.txt
```

**Read several documents as JSON Lines:**

```bash
# One JSON object per line — one document each. A single ID still prints
# a single object, so this is safe to use either way.
linkly search "onboarding" --json | jq -r '.results[].doc_id' \
  | linkly read - --json \
  | jq -r '"\(.title): \(.total_lines) lines"'
```

**Use `grep` on CLI output for further filtering:**

```bash
linkly search "security" | grep -i "auth\|token\|jwt"
```

Notes on batching:

- **`-` cannot be mixed with IDs on the command line** — pass either `-` alone or the IDs directly.
- **Partial failures don't abort the batch.** Unreadable documents are reported on stderr and the rest still print on stdout, so a downstream parser sees only good records. If _every_ ID fails, the command fails.
- **`--exit-code` treats the batch as a whole**: `grep` exits 0 when at least one document matched, 1 when none did — the same thing `grep pattern *.txt` reports.
- A cloud `doc_id` embeds the file path and can contain spaces. Piping through `-` is line-based and handles that; `xargs` (which splits on whitespace) does not.

When using `--json`, pipe through `jq` to extract specific fields before passing to the next command. This keeps token usage low and gives you precise control over what the Agent reads.
