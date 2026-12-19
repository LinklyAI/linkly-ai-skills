<!-- guide: id=troubleshooting-start audience=all title="Troubleshooting: identify your mode" -->
# Troubleshooting Linkly AI

When Linkly AI is not working as expected, follow these steps based on your connection mode.

## Step 0: Identify Your Mode

| Mode             | How you're connected                                                                                                                                    | Typical setup                                      |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| **CLI (Local)**  | Running `linkly` commands in a terminal on the same machine as the desktop app                                                                          | Default — no extra flags needed                    |
| **CLI (LAN)**    | Running `linkly` with `--lan` (saved LAN connection), or with `--endpoint` and `--token` flags                                                          | Connecting from another device on the same network |
| **CLI (Remote)** | Running `linkly` with `--remote` flag                                                                                                                   | Connecting via internet tunnel                     |
| **MCP**          | AI tool (Claude, Cursor, etc.) connects to the desktop's MCP server, or to the `mcp.linkly.ai` cloud gateway (which also serves linked cloud libraries) | Configured in the AI tool's MCP settings           |

<!-- guide: id=cli-connection-fixes audience=cli title="CLI connection problems" -->
## CLI Mode Troubleshooting

### First: Run `linkly doctor`

This is the single most useful diagnostic command. It checks every link in the connection chain and gives specific advice for each failure.

```bash
# Every connection at once: local desktop, plus remote and LAN when configured
linkly doctor

# One connection only
linkly doctor --remote
linkly doctor --lan
linkly doctor --endpoint http://192.168.1.100:60606/mcp --token <token>
```

Read the groups separately: "local failed, remote ok" on a server without a desktop is a working setup — use `--remote`. A group marked "not configured" just has no saved credentials.

### Common Issues and Solutions

#### "Port file not found"

- **Cause:** The Linkly AI desktop app isn't running — `~/.linkly/port` is written at startup.
- **Fix:** Launch the desktop app, wait a few seconds, then retry.

#### HTTP 403 "MCP is disabled in settings"

- **Cause:** The desktop app **is** running, but **Allow local access** is switched off on its Agent usage page.
- **Important:** the port file still exists and the port still answers. The local API server stays up to serve other features (browser clipping, health checks) and only the `/mcp` route is gated. So "the port is reachable" does **not** mean MCP is enabled, and a disabled MCP server does **not** produce "connection refused".
- **Fix:** Open the desktop app's Agent usage page (sidebar Agent icon → Show more) and turn on **Allow local access**. It takes effect on the next request; no restart needed.

#### `App: Unreachable` / `desktop_unreachable`

- **Meaning:** The CLI could not reach the configured Linkly AI Desktop endpoint. This is a transport result, not proof that the Desktop is stopped. In an AI-agent environment, the shell may be able to execute the CLI while its network sandbox blocks `127.0.0.1` or the LAN endpoint.
- **Recovery order:**
  1. Check whether Linkly MCP tools are available in the current agent environment. If they are, use MCP and stop retrying the sandboxed CLI.
  2. If MCP is unavailable and the shell is sandboxed, ask the user to approve retrying the **exact Linkly CLI command** outside the network sandbox. Do not recommend disabling the sandbox globally and do not request broad approval for every `linkly` subcommand.
  3. Only if the approved retry still fails, ask the user to launch or relaunch Linkly AI Desktop and try again. For LAN mode, also verify the configured host and port.

#### "Connection refused"

- **Cause:** Outside a network sandbox, nothing is listening on that port — usually a stale port file left by a crashed or force-quit app, or a wrong `--endpoint` in LAN mode. Inside an AI-agent sandbox, the same low-level failure may instead mean that localhost or LAN access is blocked.
- **Fix:** Follow the `App: Unreachable` recovery order above. If an approved retry outside the sandbox still gets connection refused, confirm the desktop app is actually running (relaunch if unsure). In LAN mode, re-check the host and port (`linkly auth status` shows the saved one).

<!-- guide: id=cli-auth-fixes audience=cli title="CLI sign-in, LAN and remote problems" -->
#### "Authentication failed" (LAN/Remote)

- **Cause:** Invalid or expired token/API key.
- **Fix (LAN):** The token changes whenever the user regenerates it in the desktop app. Ask the user to copy the current token (Agent usage → View MCP connection settings → LAN → Copy token) and save it **themselves, in their own terminal**: `linkly auth set-key <token> --lan --endpoint <url>`. Do not ask them to paste the token into the chat, and do not run the command for them.
- **Fix (Remote):** The stored key was revoked or is wrong. Run `linkly auth logout`, then sign in again with `linkly auth login` (see "Remote sign-in" below). Do not ask the user for a key.

#### "No API key configured for remote mode"

- **Cause:** `--remote` was used, but this config directory has no key. With `LINKLY_CONFIG_DIR` set, the key lives in that directory, not `~/.linkly`.
- **Fix:** Sign in with `linkly auth login` (see "Remote sign-in" below).

#### Remote sign-in (`linkly auth login`)

If you cannot wait in the foreground, use the two steps, in the same environment and config directory: `linkly auth login --no-wait --json`, give the user the `url` and `user_code`, wait for their reply, then `linkly auth login --wait --json`. Trust the CLI's result, not the user's "done". With `--json`, a failure carries a `code`:

| `code`              | Meaning and next step                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `timeout`           | Not authorized yet; the link is still valid. Run `linkly auth login --wait` again.                                       |
| `expired`           | The 10-minute link expired. Start over with `linkly auth login --no-wait`.                                               |
| `denied`            | The user clicked Deny. Ask before starting again.                                                                        |
| `no_pending_login`  | `--wait` found nothing to finish. Start with `linkly auth login --no-wait` — check you are in the same config directory. |
| `login_in_progress` | A link is already waiting. Finish it with `--wait`, or `--restart` to discard it and get a new link.                     |
| `already_logged_in` | A key is already stored here. Check it with `linkly auth status`; `linkly auth logout` first only if it should change.   |
| `network`           | The website or gateway was unreachable. Retry the same command.                                                          |

If the authorization page says the API key limit is reached, the user must revoke a key in the dashboard (Security → API Keys) and click Authorize again; meanwhile `--wait` just keeps waiting.

#### "No LAN connection saved"

- **Cause:** `--lan` was used, but no LAN address and token have been saved on this machine.
- **Fix:** Ask the user to save the LAN connection **themselves, in their own terminal**: `linkly auth set-key <token> --lan --endpoint <url>`, with the address and token from the desktop app's Agent usage → View MCP connection settings. Do not ask for the token in the chat. If the user would rather not, use `--remote` instead.

#### `linkly mcp --endpoint` is not supported

- **Cause:** The stdio bridge only serves the desktop on the same machine or the cloud gateway; it does not bridge to a desktop on the LAN.
- **Fix:** Use `linkly mcp --remote`, or have the user configure their MCP client to connect to the desktop's LAN HTTP endpoint directly (URL plus `Authorization: Bearer <token>` header, from Agent usage → View MCP connection settings). The user edits that config themselves; do not put the token into it for them.

#### "Tunnel not connected" (Remote)

- **Cause:** The desktop app's remote tunnel is not connected.
- **Fix:** On the desktop app's Agent usage page, sign in and turn on **Allow remote access (internet)** (a Pro feature; the first use includes a free trial: one computer, 7 days).
- **Note:** This only blocks access to **local** content. Linked **cloud** libraries are served by the gateway directly and stay searchable even while the tunnel is down — scope to one with `library="cloud://owner/slug"`. (Requires CLI ≥ v0.4.1; older CLIs aborted on a disconnected tunnel even for cloud-only queries.)

<!-- guide: id=cli-search-fixes audience=cli title="CLI search problems and empty results" -->
#### "No documents indexed"

- **Cause:** No folders have been added for indexing.
- **Fix:** In the desktop app, open Library → Add folder. Wait for scanning and indexing to complete.

#### Search returns no results

- **Cause:** Query terms may not match indexed content, or indexing is still in progress.
- **Fix:**
  1. Run `linkly status` to check if indexing is complete ("Watching" = ready).
  2. Try broader keywords or natural language queries.
  3. Remove `--type` or `--library` filters to widen the search across all local content.
  4. Confirm the user's target content is a supported document type (PDF, Markdown, Excel, CSV, DOCX, TXT, PPTX, DOC, RTF, EPUB, HTML, EML, MBOX, image, audio, video). Files outside this list are not indexed even if they live under indexed folders — check by running `linkly explore` and looking at the document-type distribution.
  5. For audio or video, check that transcription is switched on — it is opt-in per media kind in the desktop app's Index management → Extraction enhancements (Audio transcription / Video transcription). Until it is enabled those files are indexed by filename only.
  6. If the user expects content from a **cloud** library, confirm the connection mode reaches it — see "Cloud library content is missing" below.

#### `Invalid modified_after` / `Invalid modified_before`

- **Cause:** The date string isn't valid ISO 8601 UTC (typo, missing digits, wrong separator, or month/day out of range).
- **Fix:** Use a bare date (`2024-01-01`) or a full RFC 3339 timestamp (`2024-01-01T00:00:00Z`). The error message echoes back what you passed and the expected format — check it for typos.

#### `Invalid time_sort`

- **Cause:** `time_sort` was set to a value other than `default`, `newest`, or `oldest`.
- **Fix:** Pass `default`, `newest`, or `oldest`. `default` and omitting the flag entirely are equivalent — both keep the hybrid relevance ordering.

#### `find-paths` returns no folders

- **Cause:** The patterns missed every directory segment in the indexed paths. Two common reasons:
  - The user's wording differs from the actual folder name across languages (e.g. user says "微信" but the indexed path contains `xinWeChat`). Try several variants in a single call: `--patterns WeChat,微信,wxid,xinWeChat`.
  - The patterns only match the **filename** segment, not a directory segment. `find_paths` is a "find folders" tool — orphan filename matches are dropped silently. In that case, fall back to `linkly search` directly without `--path-glob`.
- **Fix:** Broaden or vary the patterns first. If still empty, the container may not be indexed yet (check `linkly status`) or use `linkly search` without path scoping.

#### Cloud library content is missing

- **Cause:** the connection mode doesn't reach cloud libraries. Local and LAN connections serve **local content only** — `cloud://` references are rejected there, and `list_libraries` has no cloud section to show. This is a connection boundary, not an indexing problem.
- **Fix:** switch to a connection that reaches the gateway — `linkly --remote` for CLI commands, `linkly mcp --remote` for the stdio bridge, or the `linkly-ai-cloud` connector for MCP clients. Then run `list_libraries` to get the exact `cloud://owner/slug`, and pass it as `--library`.
- **Don't** report "not found" from a local connection as if the search had been exhaustive — say which tier was searched.

<!-- guide: id=content-not-available audience=all title="Content not available and partial content" -->
#### "Content not available for '<title>'"

The document is indexed and its `doc_id` is valid, but there is no readable text. The message names the reason:

| Reason in the message                     | What it means                                                                                                  | What to tell the user                                                              |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| cloud placeholder, not downloaded locally | An online-only file from Dropbox / iCloud / OneDrive that was never materialized                               | Download it in the cloud client, wait for Linkly to index it, then retry           |
| no audio track                            | A media file with no speech to transcribe                                                                      | Nothing to read; the file is findable by name only                                 |
| transcription failed                      | Undecodable or unsupported audio                                                                               | Nothing to read                                                                    |
| signature doesn't match its extension     | A stub or renamed file whose contents aren't what the extension claims                                         | The file is likely corrupt or a placeholder                                        |
| name looks like a password or key file    | Only the name is indexed: its text looks like stored passwords or keys, or it wasn't sent to cloud recognition | Findable by name only; a `!` rule for it in the index rules brings it back in full |
| index settings now leave this file out    | An exclusion rule, a switched-off file type or a removed watch folder covers it, so it is leaving the index    | Nothing to read; change the rules or folders if it should stay                     |

**These are terminal states.** Don't re-run `search` and retry the read — the document really is in the index, it simply has no body.

#### Partial content warnings

A `read` response may say the text is incomplete (`ocr_pending` in JSON). That means a background job — OCR or media transcription — still owes text, or the extraction was truncated. Retrying later can genuinely help here, unlike the errors above. If it never resolves, the background job may have failed permanently.

<!-- guide: id=note-errors audience=all title="Note operations fail" -->
#### Note operations fail

- **`NOTE_VERSION_CONFLICT`** — someone (or something) changed the note since you read it. The error carries the actual version. Re-read it with `list` (scope `notes`), merge your change into the current body, then retry with the fresh `base_version`. **Never retry by blindly reusing the old version.**
- **`NOTE_INVALID_INPUT`** — either a required field is missing (`edit` needs `note_id` + `base_version`), or the content uses Markdown outside the allowed subset. The error lists the offending constructs. Allowed: paragraphs, line breaks, bold, strikethrough, lists. Not allowed: headings, italics, blockquotes, code, links, images, raw HTML, rules, tables, task lists, footnotes.
- **`NOTE_NOT_FOUND`** — the `note_id` doesn't exist; re-list to get a current one.
- **Tags can't be edited in the app UI on an AI-written note** — a note written by an old Desktop (< 0.11.0) may store tags only in YAML. Since 0.11.0, tags live in the body as `#tokens`; one agent edit materializes the legacy tags into the body and the note heals itself.
- **A tag keeps coming back after you remove it from `tags`** — the `tags` parameter only adds. Remove a tag by deleting its `#token` from the note `content` on edit.

<!-- guide: id=cli-connection-fixes audience=cli -->
### CLI not found

If `linkly --version` fails:

The CLI is not installed. Direct the user to: [Install Linkly AI CLI](https://linkly.ai/docs/en/use-cli)

<!-- guide: id=mcp-fixes audience=mcp title="MCP connection problems" -->
## MCP Mode Troubleshooting

When using Linkly AI through an AI tool's MCP connection (Claude, Cursor, ChatGPT, etc.):

### MCP tools not available

- **Check:** Is the Linkly AI desktop app running?
- **Check:** Is local access on? (Agent usage → Allow local access)
- **Check:** Is the AI tool configured to connect to the correct MCP endpoint?
  - Local: `http://localhost:<port>/mcp` (port shown in Agent usage → View MCP connection settings)
  - Tunnel: configured through the AI tool's connector settings
- **Note:** A running desktop is required only for **local** content. If you only need a linked **cloud** library, the gateway serves it without the desktop — scope to it with `library="cloud://owner/slug"`.

### MCP tools return errors

- **"Search failed":** The desktop app may have restarted. Wait a moment and retry.
- **"Document not found":** The document may have been moved or deleted. Search again to get fresh IDs.
- **Timeout:** The desktop app may be busy indexing. Check the app's tray icon status.

<!-- guide: id=gateway-errors audience=cli,gateway title="Cloud gateway errors" -->
### Gateway errors

The `mcp.linkly.ai` gateway reports failures in two forms.

**Tool errors** come back as a normal tool result marked as an error (`isError: true`). They mean the request was fine but something on the user's side blocked it. The text starts with a one-line summary, then the reason, a "What to do" list and, where one exists, an `Example:` of the call rewritten to work. Over the CLI they print as `Tool error: <text>`.

| Summary starts with                     | What it means and what to do                                                                                                                                                                                                                                                        |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Desktop unavailable`                   | The call defaulted to local scope but the desktop couldn't be reached, or its MCP session expired. Start the desktop and reconnect its tunnel, **or** scope the call to a cloud library.                                                                                            |
| `No local Desktop paired`               | No computer of this account has used remote access. Turn it on as the answer says (on the Free plan the first use includes a free trial: one computer, 7 days), or use an explicit cloud library.                                                                                   |
| `Pro subscription required`             | The call targeted **local** content, which needs tunnel access — a Pro feature. See "Free vs Pro" below.                                                                                                                                                                            |
| `Desktop timed out`                     | The desktop didn't answer within 30 seconds — it may be busy indexing or asleep. Retry once with a narrower request (smaller `limit`, a specific library or folder).                                                                                                                |
| `UPDATE_REQUIRED`                       | The connected desktop is too old for this tool over the tunnel. Update the desktop app, or scope the call to a cloud library.                                                                                                                                                       |
| `Remote access has expired`             | The account's free trial or its Pro plan ended, so its computers can't be reached. Cloud libraries still work. To reach them again the user subscribes to Pro, then turns on **Allow remote access (internet)** again on the computer.                                              |
| `Remote access on "…" was disconnected` | The computer the call names was disconnected: on another computer, in the dashboard, or because the plan allows fewer now. The answer says which, and lists the online ones: use one of them, or ask the user to turn **Allow remote access (internet)** on again on that computer. |
| `Device not connected`                  | The computer the call names is offline, or not one of the account's. Use an online one from the answer and search again there (ids and paths of one computer don't work on another), or ask the user to open Linkly AI on it.                                                       |
| `Ambiguous document id`                 | The id doesn't say which computer it is on, and several are online. Search again and use the new ids.                                                                                                                                                                               |

With several computers online, a `[device]` line at the end of a result or an error names the one the call went to.

Notes tools (`note_save`, and `search` / `list` with `scope="notes"`) never get the cloud-library suggestion: notes exist only on the desktop, so the only fix is to make it reachable. Don't report the notes as lost.

**Protocol errors** carry a JSON-RPC `code` and a `data` object with `reason` and `guidance`. They mean the request itself needs changing, or the cloud side failed.

| Code     | Situation                       | What it means and what to do                                                                                           |
| -------- | ------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `-32602` | Invalid arguments               | A parameter is missing or malformed. `data.reason` names it; check the tool's schema.                                  |
| `-32602` | Namespace conflict              | `doc_id` and `library` point to different namespaces (one local, one cloud). Pass a matching pair, or drop `library`.  |
| `-32602` | Mixed outline doc_ids           | One `outline` call mixed `local://` and `cloud://` IDs. Split into one call per backend.                               |
| `-32602` | References on different devices | One call named documents, or a library and documents, on different computers. Call the tool once for each computer.    |
| `-32602` | Invalid doc_id                  | The ID is stale (documents were re-indexed) or never existed. Search again for fresh IDs — never hand-edit a `doc_id`. |
| `-32601` | Unknown tool                    | The tool name isn't recognized by this server — usually a version gap. See "Version Mismatch Issues" below.            |
| `-32002` | Cloud library not found         | The `cloud://owner/slug` doesn't resolve. Re-check it with `list_libraries` — slugs can be renamed on the web side.    |
| `-32000` | Cloud tool execution failed     | The cloud backend errored while running the tool. Retry; if it persists, report it.                                    |

<!-- guide: id=free-vs-pro audience=all title="Free vs Pro" -->
### Free vs Pro

The gateway gates by **what the call targets**, not by where it came from:

- **Local content over the tunnel needs Pro or the free trial.** An account that uses remote access for the first time can use it on one computer for 7 days, counted from the first connection. After that, on a Free plan, a call that defaults to local scope (or explicitly names a local library) returns a `Remote access has expired` tool error. A trial is not repeated, and time on Pro counts as having used it.
- **Linked cloud libraries are served on all plans.** Scoping to `library="cloud://owner/slug"` works on Free.
- Purely local connections (no gateway) are unaffected — the desktop's own MCP server has no plan gating.

So on a Free plan whose trial is over, "everything fails over the cloud gateway except cloud libraries" is expected behaviour, not a broken setup. Either scope to a cloud library, or use a local connection for local content.

<!-- guide: id=mcp-fixes audience=mcp -->
### MCP connection dropped

- MCP connections can drop if the desktop app restarts or the network changes.
- Most AI tools will automatically reconnect. If not, restart the AI tool's MCP connection.

<!-- guide: id=version-mismatch audience=all title="Version mismatch problems" -->
## Version Mismatch Issues

<!-- only: cli -->
### CLI version outdated

The CLI evolves alongside the desktop app. An outdated CLI may be missing commands, parameters, or have incompatible argument syntax. (The versions below are the **CLI's own** required versions; the separate **desktop** version thresholds are in "Desktop app version outdated" further down.) Common symptoms:

- `error: unexpected argument '--library'` → CLI too old, missing library support
- `error: unexpected argument '--remote'` → CLI below v0.2.0, missing remote mode
- `error: unexpected argument '--modified-after'` / `--modified-before` / `--time-sort` → CLI below v0.4.0, missing search time filters
- `error: unrecognized subcommand 'find-paths'` → CLI below v0.4.0, missing the find_paths command
- `error: unexpected argument '--scope'` / `--tags` / `--image-text`, or `error: unrecognized subcommand 'note-save'` / `'list'` / `'completions'` → CLI below v0.6.0, missing note support, referenced-image detail and shell completions
- `error: unexpected argument '--exit-code'` → CLI below v0.6.0; without it an empty result is indistinguishable from a failure by exit code alone
- `linkly read` or `linkly grep` rejects a second document ID, or `-` is treated as a literal ID → CLI below v0.6.0, missing batch and stdin input
- `error: unexpected argument '--path'` / `--type` / `--modified-after` **on `linkly list`**, or `--library` rejected there → CLI below v0.6.1, which is where `list` grew the `folder` and `library` scopes
- `linkly doctor` not recognized → CLI needs updating
- Commands fail silently or return unexpected errors after a desktop app update

**Fix:** Update the CLI:

```bash
linkly self-update
```

After updating, verify with `linkly --version` and retry.

### `linkly pages` points to the Linkly Pages CLI

Linkly AI Pages has a CLI of its own. When `linkly pages` prints a notice that points to the Linkly Pages CLI, or fails with `error: unrecognized subcommand 'pages'`, use `pages` instead (`cli-pages`); updating `linkly` does not help. If `pages --version` fails, install it with `npm install -g linkly-pages-cli` (Node.js 20 or later), or run it as `npx linkly-pages-cli <command>`; then sign in once as `cli-pages` says.

### Desktop app version outdated

> Forward-compatibility note (read when symptoms below appear). For routine diagnostics start with **First: Run `linkly doctor`** above — that will surface a version gap as part of its checklist.

The opposite mismatch also bites: the CLI is up to date but the desktop app on the other end is on an older release whose MCP server doesn't expose the newer tools or parameters yet. Symptoms:
<!-- only: mcp -->
### Desktop app version outdated

The desktop app may be on an older release whose MCP server doesn't expose the newer tools or parameters yet. Symptoms:
<!-- only: end -->

- `Error: ... unknown tool '<name>'` (or "tool not found" / "method not found") — that tool doesn't exist in the desktop's MCP surface yet
- `Error: ... unknown field '<param>'` — the tool exists but not that parameter
- A call **looks** like it succeeded but a filter had no effect — the same documents come back as a query without it. Very old desktops silently drop parameters they don't recognise instead of erroring
- The `[meta] now=` footer / `_meta.now` field is missing from a successful document tool answer, such as `search`

Known thresholds worth naming to the user:

- **Desktop 0.11.0** — `list` with `scope="folder"` / `scope="library"`, and additive `note_save` tags. Below it, CLI v0.6.1 refuses outright on a local or LAN connection rather than sending a call that would misbehave; over the cloud gateway you get `UPDATE_REQUIRED` for the local scopes while cloud libraries keep working.
- **Linkly AI Pages** — a Desktop that predates it has no `pages` tool: the local server doesn't list it. Update the desktop app; if it is already up to date, Linkly AI Pages is not available for this account. Over the cloud gateway (the `linkly-ai-cloud` connector) `pages` does not depend on the Desktop, and neither does the Linkly Pages CLI.

<!-- only: cli -->
**Diagnose with `linkly status`** — it prints the desktop's version alongside the CLI's, and recent CLI builds show a ⚠ banner under the `App` line naming the features the desktop is too old for.
<!-- only: end -->

**Fix:** update the desktop app: Settings → About → Check for Updates, or download the latest installer from [linkly.ai](https://linkly.ai). As a rule, keep the desktop app and the CLI both current — the MCP surface has grown steadily (library scoping, path and time filters, `find_paths`, cloud libraries, media and OCR types, notes), and every gap shows up as one of the symptoms above.

### MCP schema out of sync

When the MCP tool definitions evolve (e.g., adding `list_libraries` / `find_paths`, new parameters like `library`/`path_glob`/`modified_after`/`time_sort` on `search`, or cloud-aware changes such as `cloud://owner/slug` library scoping and the `local://` / `cloud://` doc_id forms), connected AI tools may still cache the old schema. Symptoms:

- New tools not visible in the AI tool (e.g. `find_paths` doesn't appear)
- New parameters silently ignored or rejected as unknown (`modified_after`, `time_sort`, etc.)
- Stale tool descriptions
- Trailing `[meta] now=…` footer or top-level `_meta.now` field appearing in responses for the first time and the AI tool not understanding it (it's safe to ignore — see {{tool-responses|cli-json-output}})

**Fix:** Disconnect and reconnect the MCP connection in your AI tool:

- **Claude Desktop / Cursor:** Restart the app, or remove and re-add the MCP server.
- **`linkly mcp` bridge users:** Run `linkly self-update` first, then restart the `linkly mcp` process.

### Skills version outdated

The installed skill only says when to use Linkly AI and points to this guide; the guide itself comes with the CLI, the desktop app and the cloud gateway, so it matches the tools you are calling. An outdated skill rarely matters. Its version is the `linkly-ai-skill-version` line at the bottom of the skill file.

**Fix:** Run `linkly skills status` to compare the installed version against the latest, then `linkly skills update` to upgrade. The CLI also puts a one-line notice ahead of a command's output when an update is available; that notice is informational and safe to ignore. See the [Skills installation guide](https://linkly.ai/docs/en/use-skills) for other installation methods.

<!-- guide: id=troubleshooting-tips audience=all title="General troubleshooting tips" -->
## General Tips

1. **Run `linkly doctor` first** (CLI), or verify MCP tools are responding (MCP mode).
2. **Restart the desktop app** if all else fails — this resolves most transient issues.
3. **Check the system tray icon** — it shows the current indexing status and can help identify if the app is busy.

## When You Can't Resolve It

If the above steps don't fix the problem, clearly inform the user what went wrong and what they can try manually. Keep the language simple — the user may not be technical. Include the specific error message, and provide step-by-step instructions they can follow (e.g., restart the app, check settings, toggle a switch). If needed, point them to [linkly.ai/docs](https://linkly.ai/docs) or [GitHub Issues](https://github.com/LinklyAI/linkly-ai-skills/issues) for further help.
