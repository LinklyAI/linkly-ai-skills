# Linkly AI Skills

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![License](https://img.shields.io/badge/license-Apache--2.0-green)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)

The official [Agent Skill](https://agentskills.io) for [Linkly AI](https://linkly.ai). It lets Claude Code, Codex, OpenClaw and other AI agents search and read the documents on your computer.

## What is Linkly AI?

[Linkly AI](https://linkly.ai) is a desktop app for macOS, Windows and Linux. It indexes the folders you choose and gives AI agents tools to search, outline and read those files. The index stays on your computer, and every local feature is free without an account.

**It is for you if** you keep papers, reports, notes or recordings in ordinary folders and want your agent to use them without uploading or pasting files.

**Supported files:** PDF, DOCX, DOC, PPTX, XLSX, CSV, EPUB, RTF, TXT, Markdown, HTML, email (EML, and MBOX mailboxes imported one Markdown file per message), images (OCR), audio and video (speech transcription).

**How it differs from giving an agent your folders directly:**

- A coding agent reads plain text well, but has to find and convert PDFs, Office files, scans and recordings itself. Linkly AI has already indexed them.
- Search covers the meaning of a question as well as its keywords.
- The agent reads an outline first, then the sections it needs, so long documents do not fill the context window.
- The same index serves every agent you use, through MCP, the CLI or this skill.

The skill also reaches cloud libraries you have linked in Linkly AI, and can save short Markdown notes back to your library.

## Quick Start

1. [Download the Linkly AI desktop app](https://linkly.ai) and add a folder.
2. Install the skill:

   ```bash
   npx skills add LinklyAI/linkly-ai-skills
   ```

3. Ask your agent: "Search my documents for last quarter's report and summarize it."

Agents with a terminal also need the [CLI](#cli-installation). Other options are in [Installing This Skill](#installing-this-skill).

## What Does This Skill Do?

When installed, this skill enables AI agents to:

- **Search** your local documents (and linked cloud libraries) by question or keywords with relevance ranking, time windows, and path filters
- **Find paths** for fuzzy or cross-language container names ("in my WeChat", "在 Notion 笔记里") by matching against the indexed file paths
- **List** a known container — a disk folder, a library, or your notes — as a complete paged enumeration, with no search query to invent
- **Explore** the knowledge base for an overview of themes, document types, and recent activity
- **List libraries** to discover and search within specific knowledge bases
- **Browse** document outlines to understand structure before diving in
- **Grep** for specific text patterns with regex matching
- **Read** document content with line-based pagination, including OCR text from referenced images
- **List and write notes** — browse your local Markdown notes by tag, and save new ones
- **Publish** a file as a web page with Linkly AI Pages when you ask to share it
- **Diagnose issues** with `linkly doctor` when things aren't working
- **Auto-detect** whether to use CLI commands or MCP tools based on the environment
- **Guide setup** if Linkly AI is not yet installed

The skill supports two access modes:

| Mode | When Used                      | How It Works                                                                                                                                                                                                                                                                                                                   |
| ---- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CLI  | Agent has Bash/terminal access | Runs `linkly` CLI commands (preferred when both are available)                                                                                                                                                                                                                                                                 |
| MCP  | Agent has MCP tool access      | Calls `search` / `find_paths` / `outline` / `grep` / `read` / `list` / `list_libraries` / `explore` / `note_save` MCP tools — via the local server or the `mcp.linkly.ai` cloud gateway (which also serves linked cloud libraries) — and `pages` to publish a file as a web page with Linkly AI Pages when you ask to share it |

## Prerequisites

1. **Linkly AI desktop app** — [download from linkly.ai](https://linkly.ai)
2. **Linkly AI CLI** (for CLI mode) — see [installation](#cli-installation)

### CLI Installation

macOS / Linux:

```bash
curl -sSL https://updater.linkly.ai/cli/install.sh | sh
```

Or via Homebrew:

```bash
brew tap LinklyAI/tap
brew install linkly
```

Windows (PowerShell):

```powershell
irm https://updater.linkly.ai/cli/install.ps1 | iex
```

Cross-platform (requires Rust):

```bash
cargo install linkly-ai-cli
```

## Installing This Skill

### skills.sh (Recommended)

Install to all supported agents with a single command:

```bash
npx skills add LinklyAI/linkly-ai-skills
```

Or install to a specific agent:

```bash
# Claude Code only
npx skills add LinklyAI/linkly-ai-skills -a claude-code

# Codex CLI only
npx skills add LinklyAI/linkly-ai-skills -a codex

# Global install (available across all projects)
npx skills add LinklyAI/linkly-ai-skills -g
```

### Claude Code (manual)

Copy the skill to your personal skills directory:

```bash
git clone https://github.com/LinklyAI/linkly-ai-skills.git ~/.claude/skills/linkly-ai
```

Or for a specific project:

```bash
git clone https://github.com/LinklyAI/linkly-ai-skills.git .claude/skills/linkly-ai
```

### Codex CLI (OpenAI)

```bash
git clone https://github.com/LinklyAI/linkly-ai-skills.git ~/.agents/skills/linkly-ai
```

### Claude.ai (web)

Download the latest release's `.zip` asset from the [Releases](https://github.com/LinklyAI/linkly-ai-skills/releases) page, then upload it in Claude.ai → Settings → Capabilities → Skills.

### ClawHub (OpenClaw)

```bash
clawhub install linkly-ai
```

### Other AI Agents

Any AI agent that supports the [Agent Skills](https://agentskills.io) open standard can use this skill. Copy the `skills/linkly-ai/` directory to the appropriate skills location for your agent.

## Versioning

The version appears in three places (the two `SKILL.md` copies are identical), and the release workflow refuses to publish unless all three match the git tag:

| Where                                                  | Purpose                                                                                                            |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| `linkly-ai-skill-version:` at the bottom of `SKILL.md` | Authoritative. Some platforms strip frontmatter keys they don't recognise; body text always travels with the file. |
| `version:` in the `SKILL.md` frontmatter               | Convenience for tools that already parse frontmatter.                                                              |
| The badge at the top of this README                    | Human-facing.                                                                                                      |

`linkly skills status` reports the installed version against the latest published one; `linkly skills update` upgrades it.

## Repository Layout

The skill itself is short: it tells the agent when to use Linkly AI, to read the guide first, and what to do when the tools are missing. How to use the tools is the guide, which ships with the tools (`linkly guide`, and the `guide` tool of the desktop MCP server and the cloud gateway), so it always matches the version the user runs.

```
├── skills/linkly-ai/SKILL.md          # The skill
├── SKILL.md                           # Identical copy for installs that read the repository root
├── docs/                              # The guide's source
│   ├── overview.{cli,desktop,gateway}.md
│   ├── basics.md                      # Connections, workflow, best practices
│   ├── search-strategies.md
│   ├── mcp-tools-reference.md
│   ├── cli-reference.md
│   ├── pages-home.md                  # Writing a Linkly AI Pages homepage, with a starter template
│   ├── troubleshooting.md
│   └── app-guide.md                   # The desktop app itself
└── scripts/
    ├── build-guide.py                 # Build the guide JSON and its reference answers
    ├── release-guide.sh               # Tag a guide release (guide-v*)
    └── package.sh                     # Tag a skill release (v*)
```

## The guide

- `<!-- guide: id=… audience=… -->` lines above headings cut `docs/` into sections. `audience` is any of `cli`, `desktop`, `gateway`, or `all` / `mcp` for short. `docs/overview.*.md` holds the introduction each audience sees first. Refer to other parts by section id, not by file name; the build refuses file names.
- Text for some audiences only goes between `<!-- only: cli -->` (or `mcp`, `desktop`, …) and `<!-- only: end -->` lines: CLI commands for `cli`, tool calls for `mcp`. Not in `docs/app-guide.md`, which the desktop app's chat reads as it is.
- `scripts/build-guide.py` builds one JSON file per audience into `dist/guide/`, plus `guide-cases.json`: the exact answers every implementation of the tool must give. CI runs it on every pull request.
- The guide is released on its own `guide-v*` tags (`scripts/release-guide.sh`), so documentation updates never change the skill's version. Update the text when a feature merges; tag after the feature has shipped. The CLI and the desktop app pick a release up with their `scripts/sync-guide.sh`; the cloud gateway serves it within minutes.
- `scripts/package.sh` releases both: it compares the guide with the last guide release and the skill's files with the last skill release, recommends what to release (guide, skill or both) and lets you choose.

## Compatibility

This skill follows the [Agent Skills](https://agentskills.io) open standard and works with:

- [Claude Code](https://claude.ai/code) (Anthropic)
- [OpenClaw](https://openclaw.ai)
- [Codex CLI](https://github.com/openai/codex) (OpenAI)
- Any agent supporting the Agent Skills specification

## Contributing

Contributions are welcome! Please open an issue or submit a pull request on [GitHub](https://github.com/LinklyAI/linkly-ai-skills).

## Community

- [Documentation](https://linkly.ai/docs) — guides, integrations, and troubleshooting
- [Community](https://linkly.ai/docs/en/community) — every official channel in one place
- [GitHub Issues](https://github.com/LinklyAI/linkly-ai-skills/issues) — bugs and feature requests
- [YouTube](https://www.youtube.com/@LinklyAI) · [X](https://x.com/linkly_ai)

## License

[Apache-2.0](LICENSE)
