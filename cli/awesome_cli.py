#!/usr/bin/env python3
"""
awesome — Awesome Core CLI: local search and ranking for awesome-list tools.

FIRST RUN (start here):
  awesome start                      — download lists, build DB, fetch list metadata
  awesome search nmap               — search tools
  awesome web                        — open the web UI
  awesome doctor                     — diagnose common problems

Daily use:
  awesome status                    — database state and what to refresh
  awesome refresh                   — quick refresh: light backfill + build (skips download if READMEs exist)
      --full                        — full refresh: download + backfill + enrich (limited) + build
      --download                    — force README download even if local READMEs exist
      --local                       — local only: skip download
      --enrich-limit N              — enrich limit in full mode (default 1000)

Search:
  awesome search <query>              — search tools offline
      --limit N                       — number of results (default 20)
      --lang <language>               — filter by language (python, powershell, go…)
      --os <platform>                 — filter by platform (windows, linux, docker…)
      --domain <domain>               — osint, security, network, devops, ml…
      --list <owner/repo>             — only from one list
      --min-stars N                   — minimum tool stars
      --min-consensus N               — minimum independent list mentions
      --sort score|stars|consensus|underrated|gem|name
      --alive                         — only checked, alive links

Lists and facets:
  awesome langs | platforms | domains — what's in the database
  awesome lists                       — highest-quality lists
  awesome clones                      — copy/fork lists (affects ranking)
  awesome untrusted                   — scan descriptions for prompt injection
  awesome leaks                       — local scan for possible secret leaks
      --readmes [path]                — also scan raw README files (*.md)
      --repo [path]                   — scan tracked repo files (including hidden)
      --no-db                         — skip tool DB scan (e.g. audit repo only)
      --pattern REGEX                 — extra pattern (can be repeated)
  awesome audit                       — check whether the catalog is poisoned by fake lists
  awesome selfcheck                   — verify search finds 15 known tools
  awesome audit owner/repo            — audit a single repository
  awesome mcp                         — MCP server (stdio) for local agents
  awesome mcp --demo                  — show JSON-RPC exchange
  awesome list <owner/repo>           — tools from one list
  awesome mentions <url|name>         — how many lists mention a tool
  awesome why <url|name>              — ranking breakdown
  awesome evidence <url|name>         — provenance/evidence card (sources, sections, flags)
  awesome underrated [--lang X]       — good tools from small lists
  awesome gems [--lang X]             — hidden gems
  awesome repos <query>               — search lists/repositories
  awesome diff <listA> <listB>        — compare two lists (common/unique tools)
  awesome top [n]                     — top lists by stars
  awesome consensus [--limit N]       — tools with strongest curator consensus
  awesome stats                       — counts: tools, lists, languages, links
  awesome info <url|name>             — tool details + install command
  awesome watch add|list|check|remove — tracked list repositories (separate from shortlist)

Data management:
  awesome download [topic] [--limit N] — download awesome lists (works on Windows)
  awesome build                       — rebuild database from READMEs
  awesome enrich [--limit N]          — tool repository metadata (GitHub)
  awesome backfill [--limit N] [--force] [--loop] [--sleep S] — missing list metadata in batches
  awesome validate [--limit N] [--loop] [--sleep S] — refresh tool metadata; with --non-github checks external links
  awesome install <name>             — git clone a tool (runs only git)
  awesome export json|csv [path] [--redact] — export database (optionally redact secrets)

Your own list:
  awesome shortlist add nmap --note   — add a tool
  awesome shortlist                   — show your list
  awesome shortlist emit --out my.md  — Markdown to paste into your list

Other:
  awesome test                        — run smoke tests (bootstraps deps if needed)
  awesome tui                         — terminal UI (curses)
  awesome web [port]                  — start Flask web UI
  awesome demo | stats | info | install | uninstall | installed
  awesome create|add|collection|collections | audit | watch | fetch | topic | check
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cli.commands import *  # noqa: F401,F403
from cli.commands import main  # noqa: F401

# re-export underscored helpers expected by tests/old imports
from cli import commands as _commands
for _name in dir(_commands):
    if _name not in globals():
        globals()[_name] = getattr(_commands, _name)
del _name, _commands


if __name__ == "__main__":
    raise SystemExit(main() or 0)
