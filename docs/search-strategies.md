<!-- guide: id=how-search-works audience=all title="How search works" -->
# Advanced Search Strategies

Linkly AI uses **BM25 + vector hybrid retrieval**. Understanding how both signals work helps you craft better queries.

## How Search Works

- **BM25 (keyword)**: Tokenizes the query (jieba for CJK, lowercase for Latin) and matches terms against title (3x boost), filename (2x), content (1x), and path (0.5x). Multiple keywords use **OR logic** — all matching documents are returned, with higher scores for documents matching more terms.
- **Vector (semantic)**: The entire query string is encoded into a single embedding vector. Documents are ranked by cosine similarity. Results with vector distance > 0.6 are filtered as noise.
- **Hybrid fusion**: Each candidate scores its semantic similarity to the query plus a smaller bonus for its keyword score. The bonus grows when the query's words are rare in the library (an identifier, a code), so exact lookups still rank by keyword.
- **Graceful degradation**: If the embedding model is not ready, search falls back to pure BM25.
- **Number queries are keyword-only**: a query that is just a number of six or more digits — an ID, a tax or phone number such as `98.765.432/0001-10`, separators and up to two letters in a row allowed — skips the vector leg, which has nothing to match a number on. No results then usually means the number, as written, is not in the indexed text (`12345678000190` does not find `12.345.678/0001-90`). A document that is being re-processed can be missing from results for a while, so search again later before concluding the number is absent. A shorter number such as a year (`2021`), or a number with a word (`CNPJ 98.765.432/0001-10`), runs both legs. This holds for Desktop-local search; a cloud library may still run semantic search.
- **Which leg found a result**: each Desktop-local result's `matched_by` is `keyword`, `semantic` or `both`. A `semantic`-only hit may not contain the query's words — treat it as weaker evidence. `cloud://` results carry no `matched_by`; the missing field says nothing about which leg found them.
- **Pre-search path discovery**: when the user names a container by a fuzzy / cross-language word ("in my WeChat", "在 Notion 笔记里"), `find_paths` aggregates indexed paths by keyword and returns top folder candidates — pipe one as `path_glob` to scope the subsequent `search`. See ["Locate the container first"](#locate-the-container-first-with-find_paths) below.
- **Time-aware filtering and sorting**: `search` accepts `modified_after` / `modified_before` (ISO 8601 UTC) for explicit windows and `time_sort` (`newest` / `oldest`) for relative ordering. See ["Constraining by time"](#constraining-by-time) below.

## Enforcing AND across keywords

`search` is OR-only at the BM25 level — a search for `auth migration` returns documents matching `auth` **or** `migration`, ranked by overlap. When the user genuinely needs **all** terms to co-occur, chain `search` and `grep`:

<!-- only: cli -->
```bash
# Step 1: search retrieves a candidate set scored by partial overlap.
linkly search "auth migration" --limit 30

# Step 2: grep filters that set down to docs that actually contain both.
#   `grep` takes the whole ID list, and `-` reads it from the pipe.
linkly search "auth migration" --limit 30 --json \
  | jq -r '.results[].doc_id' \
  | linkly grep "auth" - --mode count --json \
  | jq -r 'select(.total_matches > 0) | .results[].doc_id' \
  | linkly grep "migration" - --mode count --json \
  | jq -r 'select(.total_matches > 0) | .results[].doc_id'
```

Each stage emits one JSON object per document, so `jq` can drop the non-matching ones before the next `grep` ever sees them.

For a single document, `--exit-code` makes the check a plain conditional:

```bash
linkly grep "auth" "$id" --mode count --exit-code >/dev/null && echo "$id matches"
```

Without `--exit-code`, `grep` exits 0 even on zero matches (success means "the search ran"), so you would have to read the count out of the JSON yourself.

<!-- only: mcp -->
```text
search({ query: "auth migration", limit: 30 })
# for each doc_id in the results, keep it only if both terms occur:
grep({ pattern: "auth", doc_id: "<ID>", output_mode: "count" })
grep({ pattern: "migration", doc_id: "<ID>", output_mode: "count" })
```

`grep` takes one `doc_id` per call: run the calls for several documents in parallel when your client allows it, and drop a document as soon as one term has zero matches.
<!-- only: end -->

For two terms a faster shortcut is to grep one (the rarer) right after `search`, since the BM25 ranking already biases toward documents matching multiple terms — most top-N results will already satisfy AND.

<!-- guide: id=query-crafting audience=all title="Writing queries" -->
## Query Crafting Strategies

### A complete question — the default

Ranking leans on meaning, and a keyword list embeds worse than the question it was cut from. Write one complete question and keep the names, dates and terms the user gave:

<!-- only: cli -->
```bash
linkly search "what was the operating margin in the 2024 quarterly financial report?" --limit 10
linkly search "how do I set up a local development environment for the backend?" --limit 10
```
<!-- only: mcp -->
```text
search({ query: "what was the operating margin in the 2024 quarterly financial report?", limit: 10 })
search({ query: "how do I set up a local development environment for the backend?", limit: 10 })
```
<!-- only: end -->

### The question in two languages — for documents in another language

When the document may be in a different language from the user's, write the question in the user's language and again in the other one, in the same query:

<!-- only: cli -->
```bash
linkly search "去年的年假政策有什么变化？ What changed in the annual leave policy last year?" --limit 10
```
<!-- only: mcp -->
```text
search({ query: "去年的年假政策有什么变化？ What changed in the annual leave policy last year?", limit: 10 })
```
<!-- only: end -->

### Exact identifiers — pass them as is

For an ID, a code, an error message or an exact phrase, pass just that. Rare words get a larger keyword bonus, and a number of six or more digits skips semantic search altogether:

<!-- only: cli -->
```bash
linkly search "ERR_CONNECTION_RESET" --limit 5
linkly search "INV-2024-00817" --limit 5
```
<!-- only: mcp -->
```text
search({ query: "ERR_CONNECTION_RESET", limit: 5 })
search({ query: "INV-2024-00817", limit: 5 })
```
<!-- only: end -->

### Synonyms and multilingual terms — leverage OR logic

Since BM25 uses OR logic, listing synonyms or translations in a single query broadens recall while still ranking multi-match documents higher:

<!-- only: cli -->
```bash
linkly search "meeting minutes notes recap summary" --limit 10
linkly search "authentication auth login sign-in" --limit 10
```
<!-- only: mcp -->
```text
search({ query: "meeting minutes notes recap summary", limit: 10 })
search({ query: "authentication auth login sign-in", limit: 10 })
```
<!-- only: end -->

## Multi-round Search

For complex information-gathering tasks, a single query is rarely enough. Use iterative rounds:

1. **Broad sweep**: Start with the core topic and a limit of 20 to survey what exists.
2. **Branch from results**: Read high-relevance snippets. Note new keywords, linked topics, or related document titles discovered in the results.
3. **Targeted follow-up**: Search with newly discovered keywords or rephrase the query using natural language for semantic coverage.
4. **Parallel queries**: When possible, run multiple independent searches in parallel (different keyword angles) and merge the doc_id sets.

<!-- guide: id=answer-accuracy audience=all title="Getting the answer right" -->
## Getting the Answer Right

Agents often lose an answer the index could have given them: they stop searching too early, trust the question over the document, or read too little of the document they found. Five habits prevent most of these misses.

### Two searches missed — change the language or the words

**When:** two searches in a row return nothing relevant. The user's library often mixes languages, and the question may be in a different language from the document that answers it.

**Do:** before saying the content is not there, translate the key terms into the other languages the library may use (Chinese, English, Japanese, …) and search again. If that also misses, try synonyms or a broader term. Only then tell the user it was not found, and list what you tried.

<!-- only: cli -->
```bash
linkly search "how do I feed a sourdough starter?" --limit 10   # miss
linkly search "sourdough starter feeding ratio" --limit 10      # miss
linkly search "酸面团 鲁邦种 喂养 サワー種" --limit 10            # translated terms
linkly search "bread baking notes" --limit 10                   # broader term
```
<!-- only: mcp -->
```text
search({ query: "how do I feed a sourdough starter?", limit: 10 })   # miss
search({ query: "sourdough starter feeding ratio", limit: 10 })      # miss
search({ query: "酸面团 鲁邦种 喂养 サワー種", limit: 10 })            # translated terms
search({ query: "bread baking notes", limit: 10 })                   # broader term
```
<!-- only: end -->

### Details in the question are clues, not facts

**When:** the user gives a specific year, count, amount, name or title ("the 2019 budget that set aside 40,000 for travel").

**Do:** use the details to find the document, then check each one against the text. If a detail does not match — the amount is in the 2020 budget, not the 2019 one — say so plainly, and answer what the user actually wants to know. Don't keep searching with the wrong detail, and don't quietly answer with a figure for a neighboring year.

<!-- only: cli -->
```bash
linkly search "which budget set aside 40,000 for travel in 2019?" --limit 10
linkly grep "40,000" <ID> -C 3          # the line is in the 2020 budget
```
<!-- only: mcp -->
```text
search({ query: "which budget set aside 40,000 for travel in 2019?", limit: 10 })
grep({ pattern: "40,000", doc_id: "<ID>", context: 3 })   # the line is in the 2020 budget
```
<!-- only: end -->

> The 40,000 travel line is in the **2020** budget, not 2019. The 2019 budget sets aside …

### Summary questions — find every document first, then read each

**When:** the user asks for a summary or a roundup ("what do my documents say about X?", "list every remote-work rule in our policies"). The points are usually spread across several documents, and the usual failure is missing one or two of them.

**Do:**

1. Search with several phrasings (a full question, keywords, the other languages of the library) and merge the `doc_id`s into one list of relevant documents.
2. Read the relevant sections of **each** document on that list — not only the top hit. Use `outline` to find the section in long documents.
3. In the answer, say which documents you read, and say plainly what you could not cover (documents you skipped, sections you did not open, results beyond the `limit`).

<!-- only: cli -->
```bash
linkly search "what are our rules for working remotely?" --limit 20
linkly search "remote work home office policy allowance" --limit 20
linkly search "远程办公 在家办公 规定 リモートワーク" --limit 20
linkly outline <ID1> <ID2> <ID3>
```
<!-- only: mcp -->
```text
search({ query: "what are our rules for working remotely?", limit: 20 })
search({ query: "remote work home office policy allowance", limit: 20 })
search({ query: "远程办公 在家办公 规定 リモートワーク", limit: 20 })
outline({ doc_ids: ["<ID1>", "<ID2>", "<ID3>"] })
```
<!-- only: end -->

### Long documents — outline first, then read whole sections

**When:** a result has `has_outline: true` and many lines (`total_lines`), or the answer has to be gathered from several places in one document.

**Do:** run `outline` and read the matching sections by their line ranges (`[L30-50]` → offset 30, limit 21). After a `grep` hit, read the whole section that contains the hit, not only the matched lines and their context — lists and conditions often continue past the grep window.

<!-- only: cli -->
```bash
linkly outline <ID>
# [3] When to seek help [L120-168, 49行]
linkly read <ID> --offset 120 --limit 49
```
<!-- only: mcp -->
```text
outline({ doc_ids: ["<ID>"] })
# [3] When to seek help [L120-168, 49行]
read({ doc_id: "<ID>", offset: 120, limit: 49 })
```
<!-- only: end -->

If the question asks for five warning signs and the lines you read show four, read the rest of the section before answering.

### Only something similar was found — don't present it as the answer

**When:** the question is about one specific thing ("my last electricity bill", "our lease agreement") and the results contain only something close to it — a company expense sheet with an electricity line, a lease template.

**Do:** answer only when the document really is the thing the user means. Otherwise, say what you found and that it is not what they asked for, and let them decide whether it helps.

> I didn't find your electricity bill. The closest match is a company expense sheet (`office/expenses-2024.xlsx`) with an electricity line — it is not a personal bill.

<!-- guide: id=search-patterns audience=all title="Search patterns for common tasks" -->
## Complex Scenario Patterns

### Cross-document information aggregation

When assembling information scattered across many documents:

1. Search with multiple query variants (keyword-style + semantic-style) to maximize recall.
2. Ask for JSON output when you need to collect `doc_id`s from many results; the default Markdown is shorter to read.
3. Use snippets to triage — only read documents whose snippets confirm relevance.
4. Watch for duplicate documents: the index may contain copies of the same content at different paths. Compare titles and snippets to avoid redundant reads.
5. Read short documents directly; use outline first for long ones.

### Finding a document you know exists

Try in this order:

1. **Exact title or phrase** — most precise, relies on BM25.
2. **Key content fragment** — search for a memorable sentence or data point.
3. **Semantic description** — describe the document's topic in natural language.
4. **Remove type filters** — drop the type filter to search all formats.
5. **In a specific container** — when the user mentions a folder/app ("in my WeChat", "in my Notion notes"), run `find_paths` first to discover the real path, then scope `search` to it with a path glob (`*<segment>*`). See `find-paths-first`.

### Using grep for targeted pattern matching

After finding documents with `search`, use `grep` to locate specific content without reading entire files:

<!-- only: cli -->
1. **Known terms or names**: `linkly grep "John Smith" <ID>` — find exact references to a person, product, or concept.
2. **Codes or identifiers**: `linkly grep "INV-\d{4}" <DOC_ID> -i` — search for invoice numbers, error codes, etc. To scan multiple documents, pass all the IDs in one call (`linkly grep "INV-\d{4}" <ID1> <ID2> -i`) or pipe them in via `-` — no shell loop needed.
3. **Count occurrences**: `linkly grep "TODO|FIXME" <ID> --mode count` — quickly tally matches.
4. **Context for understanding**: `linkly grep "pattern" <ID> -C 3` — see surrounding lines.
5. **Combine with read**: After finding a match at line N, read the whole section that contains it — its line range comes from `linkly outline <ID>`. Without an outline, use `linkly read <ID> --offset N-10 --limit 30` to read the surrounding context.
<!-- only: mcp -->
1. **Known terms or names**: `grep({ pattern: "John Smith", doc_id: "<ID>" })` — find exact references to a person, product, or concept.
2. **Codes or identifiers**: `grep({ pattern: "INV-\d{4}", doc_id: "<ID>", case_insensitive: true })` — search for invoice numbers, error codes, etc. `grep` takes one `doc_id` per call; to scan several documents, call it once per document.
3. **Count occurrences**: `grep({ pattern: "TODO|FIXME", doc_id: "<ID>", output_mode: "count" })` — quickly tally matches.
4. **Context for understanding**: `grep({ pattern: "...", doc_id: "<ID>", context: 3 })` — see surrounding lines.
5. **Combine with read**: After finding a match at line N, read the whole section that contains it — its line range comes from `outline`. Without an outline, read about 30 lines around it: `read({ doc_id: "<ID>", offset: N-10, limit: 30 })`.
<!-- only: end -->

**When to use grep vs outline:**

- Use **outline** when you need to understand the document's overall structure (sections, headings, hierarchy).
- Use **grep** when you know what specific text to look for (names, dates, terms, identifiers, keywords).
- They are complementary: outline tells you _where_ things are structurally, grep tells you _where_ things are textually.

### From overview to targeted search

When the user's request is broad or exploratory ("what do I have about AI?", "summarize my knowledge base"), start with `explore` to understand the landscape, then drill down with `search`:

<!-- only: cli -->
```bash
linkly explore                                           # see themes, dirs, keywords, recent activity
linkly search "machine learning" --limit 10              # follow up on a keyword
linkly search "report" --path-glob "*2024*" --limit 5    # follow up on a directory
linkly search "design" --path-glob "*linkly-ai-v3*"      # follow up on a recently active directory
```
<!-- only: mcp -->
```text
explore({})                                                      # see themes, dirs, keywords, recent activity
search({ query: "machine learning", limit: 10 })                 # follow up on a keyword
search({ query: "report", path_glob: "*2024*", limit: 5 })       # follow up on a directory
search({ query: "design", path_glob: "*linkly-ai-v3*" })         # follow up on a recently active directory
```
<!-- only: end -->

The explore output includes a **Recent Activity** section showing directories with changes in the last 7 days. Use this to answer questions like "what have I been working on?" or to focus searches on actively maintained content.

This two-step pattern avoids blind searches and produces more relevant results.

<!-- guide: id=find-paths-first audience=all -->
### Locate the container first with `find_paths`

When the user describes a target by a fuzzy or cross-language container name ("find shopping receipts in my WeChat", "搜一下我 Notion 笔记里的产品方案", "stuff in my work backup folder") and you don't yet know the on-disk path, jumping straight to `search` with a guessed `path_glob` is fragile — the actual folder is usually named after a real app/SDK identifier (`xinWeChat`, `notion`, `wxid_*`) that the user wouldn't say out loud.

The robust pattern is two-step:

1. **Discover the path with `find_paths`** — pass several variants in a single call (translation pairs, casing, real-app names if known) so they're OR-matched in one round-trip.
2. **Scope the actual content `search`** — take a distinctive segment of any returned folder path (often the leaf or a unique sub-segment) and pass it as the path glob (`*<segment>*`). The GLOB is substring-matched, so a partial segment works as well as a full prefix. To scope to the whole folder, copy that candidate's `path_glob` field verbatim instead — it is already glob-quoted, so a folder name containing `* ? [` still matches literally.

<!-- only: cli -->
```bash
# 1. discover real path
linkly find-paths --patterns WeChat,微信,wxid --limit 5
# → top candidate ends with /com.tencent.xinWeChat (940 files aggregated under it)

# 2. scope the content search
linkly search "购物订单 receipt" --path-glob "*xinWeChat*" --limit 10
```
<!-- only: mcp -->
```text
# 1. discover real path
find_paths({ patterns: ["WeChat", "微信", "wxid"], limit: 5 })
# → top candidate ends with /com.tencent.xinWeChat (940 files aggregated under it)

# 2. scope the content search
search({ query: "购物订单 receipt", path_glob: "*xinWeChat*", limit: 10 })
```
<!-- only: end -->

**Branch on what the user actually wanted from the container:**

- **A topic inside it** ("receipts in my WeChat") → step 2 above: `search` scoped by the path glob.
- **Its contents** ("what's in that folder?", "list the PDFs in there") → `list` with scope `folder` and the candidate's path. Enumeration is complete and paginated; a search is ranked and capped, so it can never answer "what is there". Pass the candidate's `path` field here, **not** its `path_glob` — `list` takes an address, and the glob-quoted form would be matched literally.

<!-- only: cli -->
```bash
linkly find-paths --patterns reports --limit 5
linkly list --scope folder --path /Users/me/Documents/reports --type pdf
```
<!-- only: mcp -->
```text
find_paths({ patterns: ["reports"], limit: 5 })
list({ scope: "folder", path: "/Users/me/Documents/reports", doc_types: ["pdf"] })
```
<!-- only: end -->

<!-- only: cli -->
For a **cloud library**, scope `find_paths` to it (over `--remote`) and carry the returned `cloud://owner/slug` reference into the follow-up `search`:

```bash
linkly find-paths --patterns docs,guide --remote --library "cloud://blueeon/design-system"
linkly search "onboarding" --remote --library "cloud://blueeon/design-system" --path-glob "*guides*"
```
<!-- only: mcp -->
For a **cloud library**, scope `find_paths` to it and carry the returned `cloud://owner/slug` reference into the follow-up `search`:

```text
find_paths({ patterns: ["docs", "guide"], library: "cloud://blueeon/design-system" })
search({ query: "onboarding", library: "cloud://blueeon/design-system", path_glob: "*guides*" })
```
<!-- only: end -->

(A flat cloud library with no sub-folders yields no candidates — search it directly instead.)

**Aggregation caveat:** `find_paths` is a "find folders" tool. Files whose patterns only match the **filename** (not any directory segment) are dropped silently. If `find_paths` returns zero folders despite obvious filename matches, fall back to `search` directly — it can still match against filenames via the `filename` BM25 field.

**Skip this step when:**

- The query is purely about content/topic ("find resumes", "find AI papers about transformers") — call `search` directly.
- The user is filtering only by file type ("all my PDFs") — use `search` with a type filter (`pdf`) directly.

**Common container patterns** — pre-baked variant sets you can pass straight to `patterns`:

| User says             | Suggested `patterns`                | Typical real-path segment                          |
| --------------------- | ----------------------------------- | -------------------------------------------------- |
| WeChat / 微信         | `WeChat,微信,wxid,xinWeChat`        | `com.tencent.xinWeChat`, `wxid_*`                  |
| Notion 笔记           | `Notion,notion`                     | `Notion`                                           |
| iCloud / iCloud Drive | `iCloud,CloudDocs,Mobile Documents` | `Mobile Documents/com~apple~CloudDocs` (macOS 13+) |
| OneDrive              | `OneDrive`                          | `OneDrive`, `OneDrive - <Tenant>`                  |
| Google Drive          | `Google Drive,GoogleDrive,DriveFS`  | `CloudStorage/GoogleDrive-*`, `Google Drive`       |
| Dropbox               | `Dropbox`                           | `Dropbox`                                          |
| 飞书 / Lark           | `Lark,Feishu,飞书`                  | `Lark`, `Feishu`                                   |
| 钉钉 / DingTalk       | `DingTalk,钉钉,dingtalk`            | `DingTalk`                                         |
| Zotero                | `Zotero,zotero`                     | `Zotero/storage`                                   |

The first column matches what users actually say; the third column is the real on-disk identifier `find_paths` is going to surface.

<!-- guide: id=search-notes audience=all -->
### Searching the user's notes

Notes are short local Markdown cards. Two different tools reach them, and picking the wrong one wastes a round-trip:

| The user wants                     | Use                                                  |
| ---------------------------------- | ---------------------------------------------------- |
| To browse, or to filter by tag     | `list` with scope `notes` (and tags) — enumerates    |
| To find notes mentioning something | `search` with scope `notes` — full-text              |

<!-- only: cli -->
```bash
linkly list --scope notes --tags project           # "show my project notes"
linkly search "onboarding checklist" --scope notes  # "did I write anything about onboarding?"
```
<!-- only: mcp -->
```text
list({ scope: "notes", tags: ["project"] })                       # "show my project notes"
search({ query: "onboarding checklist", scope: "notes" })          # "did I write anything about onboarding?"
```
<!-- only: end -->

⚠️ **Scope `notes` ignores the library and path-glob filters.** Passing them together doesn't error — the path/library filter is silently dropped, and you get results from the whole notes folder. If you need both a path filter and note content, search without the notes scope and filter the results yourself.

Start from `list` when the user's phrasing is about the notes themselves ("my notes", "notes tagged X", "recent notes"); start from `search` when it's about a topic. `list` responses carry `available_tags`, which is the reliable way to learn what tag vocabulary the user actually uses — guessing tag names produces empty results.

The same split applies one level up: `list` with scope `folder` or `library` enumerates a container the user can name, while `search` ranks a topic across one. Notes are simply the third container `list` knows about, not a separate tool.

<!-- guide: id=search-derived-text audience=all title="Searching OCR text and transcripts" -->
### Searching derived text (OCR and transcripts)

Several document types have no literal text in the file — Linkly indexes text _derived_ from them, and that changes how queries behave:

- **Images and scanned PDFs** are indexed from OCR output. Search matches recognized text, so expect OCR-typical noise: split words, confused characters, missing punctuation. Prefer distinctive multi-word phrases over exact strings, and drop punctuation from the query.
- **Audio and video** are indexed from transcripts. Search matches what was _said_, so query with spoken phrasing rather than document phrasing ("we decided to postpone" rather than "decision: postponed"). `outline` on these returns chapters and time spans (`HH:MM:SS`) instead of headings — use it to jump to the right moment, then `read` that range.

<!-- only: cli -->
```bash
linkly search "quarterly revenue slide" --type image      # scanned/photographed content
linkly search "we should postpone the launch" --type audio,video
linkly outline <MEDIA_ID>                                 # chapters + time spans
```
<!-- only: mcp -->
```text
search({ query: "quarterly revenue slide", doc_types: ["image"] })            # scanned/photographed content
search({ query: "we should postpone the launch", doc_types: ["audio", "video"] })
outline({ doc_ids: ["<MEDIA_ID>"] })                                           # chapters + time spans
```
<!-- only: end -->

If media searches return nothing at all, transcription may simply be switched off — it is opt-in per media kind in the desktop app's Index management → Extraction enhancements. Check that before concluding the content isn't there.

To pull the text out of images _referenced by_ another document (a clipped article, a report with screenshots), don't search for the images separately — read the host document with image text set to `full`.

### When a document is searchable but unreadable

Some documents appear in search results (their filename and path are indexed) but have no readable body. `read` and `grep` then fail with an explicit reason:

- a cloud-storage placeholder that was never downloaded locally
- a media file with no audio track, or one whose transcription failed
- a file whose signature doesn't match its extension (a stub or renamed file)

**This is a terminal state, not a transient error.** Relay the reason to the user — for cloud placeholders, that they should download the file in their cloud client and wait for indexing. Do **not** re-run `search` and retry the read: the `doc_id` is valid and stable, the text simply doesn't exist yet.

<!-- guide: id=search-filters audience=all title="Filtering by time, library and path" -->
### Constraining by time

`search` supports two complementary time mechanisms. They can be combined.

<!-- only: cli -->
**Window (explicit range)** — use `--modified-after` / `--modified-before` for queries with an explicit time scope. Both accept ISO 8601 UTC: a bare date `2024-01-01` (expanded to `00:00:00Z`) or a full RFC 3339 timestamp `2024-01-01T00:00:00Z`. Both bounds are inclusive.
<!-- only: mcp -->
**Window (explicit range)** — use `modified_after` / `modified_before` for queries with an explicit time scope. Both accept ISO 8601 UTC: a bare date `2024-01-01` (expanded to `00:00:00Z`) or a full RFC 3339 timestamp `2024-01-01T00:00:00Z`. Both bounds are inclusive.
<!-- only: end -->

<!-- only: cli -->
```bash
linkly search "quarterly report"  --modified-after 2024-07-01 --modified-before 2024-09-30  # Q3 2024
linkly search "weekly retro"      --modified-after 2024-01-01 --modified-before 2024-12-31  # all of 2024
linkly search "incident postmortem" --modified-before 2022-12-31                            # everything before 2023
```
<!-- only: mcp -->
```text
search({ query: "quarterly report", modified_after: "2024-07-01", modified_before: "2024-09-30" })  # Q3 2024
search({ query: "weekly retro", modified_after: "2024-01-01", modified_before: "2024-12-31" })      # all of 2024
search({ query: "incident postmortem", modified_before: "2022-12-31" })                           # everything before 2023
```
<!-- only: end -->

<!-- only: cli -->
**Sort (relative ordering)** — use `--time-sort newest` or `--time-sort oldest` for queries that ask for "the most recent / earliest" without a fixed window. The candidate set is selected by the same hybrid retrieval, then reordered by `modified_at` after dedup.
<!-- only: mcp -->
**Sort (relative ordering)** — use `time_sort: "newest"` or `"oldest"` for queries that ask for "the most recent / earliest" without a fixed window. The candidate set is selected by the same hybrid retrieval, then reordered by `modified_at` after dedup.
<!-- only: end -->

<!-- only: cli -->
```bash
linkly search "team standup notes" --time-sort newest --limit 10
linkly search "first version of the design doc" --time-sort oldest --limit 5
```
<!-- only: mcp -->
```text
search({ query: "team standup notes", time_sort: "newest", limit: 10 })
search({ query: "first version of the design doc", time_sort: "oldest", limit: 5 })
```
<!-- only: end -->

**Combining both** — useful for "the most relevant document from a specific window" or "earliest entry in 2024":

<!-- only: cli -->
```bash
linkly search "release notes" --modified-after 2024-01-01 --modified-before 2024-12-31 --time-sort oldest
```
<!-- only: mcp -->
```text
search({ query: "release notes", modified_after: "2024-01-01", modified_before: "2024-12-31", time_sort: "oldest" })
```
<!-- only: end -->

**Computing relative dates** — when the user phrases the time as "last 7 days", "in the last 30 days", "after July 1, 2024", read the `now` value from any prior tool response (Markdown footer `[meta] now=…` or JSON `_meta.now`) and do the date math from there. Don't guess the current date from the model's training cutoff. Phrases like "this year" or "this month" are ambiguous (calendar vs rolling window) — when the user uses them, ask a brief clarifying question or default to the calendar interpretation (Jan 1 of the current year through `now`).

### Scoped search with libraries

Libraries scope a search to one knowledge domain. **Local** libraries (folder collections on the Desktop) are addressed by name or `local://<id>`, through the cloud gateway by `local://<device>/<id>`; **cloud** libraries (linked via Linkly Web) are addressed `cloud://<owner>/<slug>` and are available in MCP mode (or via the CLI's `--remote`). Use the `library` parameter to restrict search scope:

<!-- only: cli -->
```bash
linkly list-libraries                                    # see what's available
linkly search "transformer architecture" --library my-research --limit 10
```
<!-- only: mcp -->
```text
list_libraries({})                                                          # see what's available
search({ query: "transformer architecture", library: "my-research", limit: 10 })
```
<!-- only: end -->

**When to use:**

- The user explicitly names a library: "search in my-research for..."
- The user has been working within a library context in the current session

**When NOT to use:**

- General searches like "find my PDF about X" → omit the library
- You're unsure which library → omit it and search the user's local content, or ask

Libraries are optional — **omit the library by default**. But be precise about what that means: omitting it searches all of the user's **local** indexed content (with several computers online, the default computer's), not "everything". Cloud libraries and the other computers are never included implicitly; each one must be named explicitly, one search per library or computer. A query that comes back empty therefore has two possible meanings — the content genuinely isn't indexed, or it lives in a cloud library or on a computer you never searched. Don't report the first when you haven't ruled out the second.

### Filtering by file path

<!-- only: cli -->
Use `--path-glob` to narrow results by **path or directory**, not by file type. For file-type filtering use `--type` — `--path-glob "*.pdf"` is a string suffix match that misses documents with mismatched or missing extensions, while `--type pdf` filters on the parsed document type recorded at index time.
<!-- only: mcp -->
Use `path_glob` to narrow results by **path or directory**, not by file type. For file-type filtering use `doc_types` — `path_glob: "*.pdf"` is a string suffix match that misses documents with mismatched or missing extensions, while `doc_types: ["pdf"]` filters on the parsed document type recorded at index time.
<!-- only: end -->

<!-- only: cli -->
```bash
linkly search "meeting notes" --path-glob "*2024*"        # files with "2024" in path
linkly search "design" --path-glob "*projects/frontend*"  # specific directory
linkly search "release notes" --type pdf                  # type filter (correct)
linkly search "release notes" --path-glob "*.pdf"         # ⚠ avoid: misses .PDF, .pdf.encrypted, mistyped extensions
```
<!-- only: mcp -->
```text
search({ query: "meeting notes", path_glob: "*2024*" })         # files with "2024" in path
search({ query: "design", path_glob: "*projects/frontend*" })   # specific directory
search({ query: "release notes", doc_types: ["pdf"] })          # type filter (correct)
search({ query: "release notes", path_glob: "*.pdf" })          # ⚠ avoid: misses .PDF, .pdf.encrypted, mistyped extensions
```
<!-- only: end -->

The path glob and the library can be combined for precise scoping.

### Handling large result sets

- Start with a limit of 5 to check relevance quickly.
- If results look promising, raise it to 20 or 50.
- Prefer multiple focused searches over a single broad one with high limit.
