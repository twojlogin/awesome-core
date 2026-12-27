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

HELP_EN = __doc__

HELP_PL = """
awesome — CLI Awesome Core: lokalne wyszukiwanie i sortowanie awesome list.

PIERWSZE URUCHOMIENIE (zacznij tutaj):
  awesome start                      — pobiera listy, buduje bazę, pobiera metadane list
  awesome search nmap               — szukaj narzędzi
  awesome web                        — uruchom przeglądarkę
  awesome doctor                     — diagnostyka typowych problemów

Codziennie:
  awesome status                    — co jest w bazie i co warto odświeżyć
  awesome refresh                   — szybkie odświeżenie: lekki backfill + build (bez download, jeśli README są lokalnie)
      --full                        — pełne odświeżenie: download + backfill + enrich (z limitem) + build
      --download                    — wymuś pobieranie README nawet gdy są lokalnie
      --local                       — tylko lokalnie: bez download
      --enrich-limit N              — limit enrich w trybie pełnym (domyślnie 1000)

Wyszukiwanie:
  awesome search <zapytanie>          — szukaj narzędzi offline
      --limit N                       — liczba wyników (domyślnie 20)
      --lang <język>                  — filtr języka (python, powershell, go…)
      --os <platforma>                — filtr platformy (windows, linux, docker…)
      --domain <domena>               — osint, security, network, devops, ml…
      --list <owner/repo>             — tylko z jednej listy
      --min-stars N                   — minimalne gwiazdki
      --min-consensus N               — minimalna liczba niezależnych list
      --sort score|stars|consensus|underrated|gem|name
      --alive                         — tylko sprawdzone, żywe linki

Listy i fasetki:
  awesome langs | platforms | domains — co jest w bazie
  awesome lists                       — listy z najwyższą oceną jakości
  awesome clones                      — kopie i forki list (wpływ na ranking)
  awesome untrusted                   — skan opisów pod kątem prompt injection
  awesome leaks                       — lokalny skan możliwych wycieków sekretów
      --readmes [ścieżka]             — skanuj też surowe README (*.md)
      --repo [ścieżka]                — skanuj pliki śledzone w repo (w tym ukryte)
      --no-db                         — pomiń skan bazy narzędzi (np. audyt samego repo)
      --pattern REGEX                 — dodatkowy wzorzec (można podać wiele razy)
  awesome audit                       — czy katalog nie jest zatruty fałszywymi listami
  awesome selfcheck                   — czy wyszukiwanie znajduje 15 znanych narzędzi
  awesome audit owner/repo            — audyt jednego repozytorium
  awesome mcp                         — serwer MCP (stdio) dla lokalnych agentów
  awesome mcp --demo                  — pokaż wymianę JSON-RPC
  awesome list <owner/repo>           — narzędzia z listy
  awesome mentions <url|nazwa>        — w ilu listach jest narzędzie
  awesome why <url|nazwa>             — rozkład rankingu
  awesome underrated [--lang X]        — dobre z małych list
  awesome gems [--lang X]             — ukryte perełki
  awesome repos <zapytanie>           — szukaj list/repozytoriów
  awesome top [n]                     — top list wg gwiazdek
  awesome consensus [--limit N]       — narzędzia z największą zgodą kuratorów
  awesome stats                       — liczby: narzędzia, listy, języki, linki
  awesome info <url|nazwa>            — dane narzędzia + komenda instalacji
  awesome watch add|list|check|remove — śledzone repozytoria list (osobne od shortlist)

Zarządzanie danymi:
  awesome download [topic] [--limit N] — pobierz awesome listy (działa na Windows)
  awesome build                       — przebuduj bazę z README
  awesome enrich [--limit N]          — metadane repozytoriów narzędzi (GitHub)
  awesome backfill [--limit N] [--force] [--loop] [--sleep S] — metadane brakujących list porcjami
  awesome validate [--limit N] [--loop] [--sleep S] — odśwież metadane narzędzi; z --non-github sprawdza linki spoza GitHuba
  awesome install <nazwa>            — git clone narzędzia (uruchamia tylko git)
  awesome export json|csv [ścieżka]  — eksport bazy

Twoja własna lista:
  awesome shortlist add nmap --note   — włóż narzędzie
  awesome shortlist                   — co masz na liście
  awesome shortlist emit --out moja.md — Markdown do wklejenia w listę

Inne:
  awesome test                        — uruchom smoke testy (dobierze .venv/bootstrap jeśli trzeba)
  awesome tui                         — interfejs terminalowy (curses)
  awesome web [port]                  — uruchom Flask
  awesome demo | stats | info | install | uninstall | installed
  awesome create|add|collection|collections | audit | watch | fetch | topic | check
"""


def cli_lang(args=None):
    """EN by default; PL optional via AWESOME_LANG=pl or --lang pl."""
    env = os.environ.get("AWESOME_LANG", "").lower()
    if env.startswith("pl"):
        return "pl"
    if args:
        for i, a in enumerate(args):
            if a == "--lang" and i + 1 < len(args):
                return "pl" if str(args[i + 1]).lower().startswith("pl") else "en"
            if a.startswith("--lang="):
                v = a.split("=", 1)[1].lower()
                return "pl" if v.startswith("pl") else "en"
    return "en"


def cli_is_pl(args=None):
    return cli_lang(args or sys.argv[1:]) == "pl"


def help_text(args=None):
    return HELP_PL if cli_is_pl(args) else HELP_EN


import difflib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.curator import ToolCurator
from core.database import AwesomeDB
from core.tools_db import ToolsDB
from core.trust import assess_repo, audit_repo, github_token
from core.watcher import RepoWatcher

BASE_DIR = Path(__file__).parent.parent


README_DIR = BASE_DIR / "offline-db" / "data" / "readmes"


INDEX_FILE = BASE_DIR / "offline-db" / "data" / "index.json"


def print_tools(results, limit=20, show_url=True):
    ui_pl = cli_is_pl()
    if not results:
        print("Brak wyników." if ui_pl else "No results.")
        return
    shown_rows = results[:limit]
    for i, tool in enumerate(shown_rows, 1):
        tool_lang = tool.get("lang") or "?"
        lists = tool.get("lists_count", 0)
        stars = tool.get("tool_stars") or tool.get("source_stars") or 0
        badge = f"{tool.get('score', 0):.0f} {'pkt' if ui_pl else 'pts'}"
        label = tool.get("display_name") or tool.get("name", "?")
        taken = tool.get("name_taken_by")
        suffix = f"  ← {taken} {'narzędzia o tej nazwie' if ui_pl else 'tools share this name'}" if taken else ""
        print(f"  {i:2d}. {label}{suffix}")
        if ui_pl:
            print(
                f"      {tool_lang:<12} list: {lists:<3} gwiazdki: {stars:<7} "
                f"jakość listy: {badge}"
            )
        else:
            print(
                f"      {tool_lang:<12} lists: {lists:<3} stars: {stars:<7} "
                f"list quality: {badge}"
            )
        if tool.get("platform"):
            print(f"      {'platforma' if ui_pl else 'platform'}: {tool['platform']}")
        if tool.get("description"):
            print(f"      {tool['description'][:110]}")
        if show_url and tool.get("url"):
            print(f"      {tool['url']}")
    if len(results) > limit:
        more = len(results) - limit
        print(f"  ... i {more} więcej" if ui_pl else f"  ... and {more} more")


def cmd_langs(db):
    ui_pl = cli_is_pl()
    print("\nJęzyki narzędzi (top 30):" if ui_pl else "\nTool languages (top 30):")
    for lang, count in db.langs(min_count=5, limit=30):
        print(f"  {count:>7}  {lang}")


def cmd_platforms(db):
    ui_pl = cli_is_pl()
    print("\nPlatformy:" if ui_pl else "\nPlatforms:")
    for name, count in db.platforms(min_count=5, limit=30):
        print(f"  {count:>7}  {name}")


def cmd_domains(db):
    ui_pl = cli_is_pl()
    print("\nDomeny:" if ui_pl else "\nDomains:")
    for name, count in db.domains(min_count=5, limit=30):
        print(f"  {count:>7}  {name}")


def cmd_lists(db, n=20):
    ui_pl = cli_is_pl()
    print(f"\nListy z najwyższą oceną jakości ({n}):" if ui_pl else f"\nHighest-quality lists ({n}):")
    for row in db.best_lists(n=n, min_tools=10):
        label = "narzędzi" if ui_pl else "tools"
        print(
            f"  {row['quality']:.2f}  {row['stars']:>7}★  "
            f"{row['unique_tool_count']:>5} {label}  {row['full_name']}"
        )


def cmd_list(db, repo_name):
    ui_pl = cli_is_pl()
    stats = db.get_list_stats(repo_name)
    tools = db.by_source_repo(repo_name, limit=200)
    if not tools:
        print(f"\nLista '{repo_name}' nie ma narzędzi w bazie." if ui_pl else f"\nList '{repo_name}' has no tools in the database.")
        return
    header = (f"\n{repo_name}: {len(tools)} narzędzi" if ui_pl else f"\n{repo_name}: {len(tools)} tools")
    if stats:
        label = "jakość" if ui_pl else "quality"
        header += f" | {label} {stats.get('quality', 0):.2f} | {stats.get('stars', 0)}★"
    print(header)
    print_tools(tools, 40, show_url=False)


def cmd_diff_lists(db, a, b):
    pl = cli_is_pl()
    report = db.diff_lists(a, b, limit=15)
    print(f"\n{report['a']}  vs  {report['b']}")
    if pl:
        print(f"  A: {report['a_count']} narzędzi | B: {report['b_count']} narzędzi")
        print(f"  wspólne: {report['common_count']} | tylko A: {report['only_a_count']} | tylko B: {report['only_b_count']}")
    else:
        print(f"  A: {report['a_count']} tools | B: {report['b_count']} tools")
        print(f"  common: {report['common_count']} | only A: {report['only_a_count']} | only B: {report['only_b_count']}")
    def show(title, items):
        print(f"\n{title}:")
        if not items:
            print("  -")
            return
        for t in items:
            name = t.get('name') or t.get('url_norm') or '?'
            print(f"  - {name} (score {int(t.get('score') or 0)}, ★{int(t.get('tool_stars') or 0)}) {t.get('url','')}")
    show(("Wspólne" if pl else "Common"), report["common"])
    show(("Tylko A" if pl else "Only A"), report["only_a"])
    show(("Tylko B" if pl else "Only B"), report["only_b"])


def cmd_mentions(db, needle):
    ui_pl = cli_is_pl()
    tool = db.get_tool_by_url(needle) or db.tool_by_name(needle)
    if not tool:
        print(f"Nie znaleziono narzędzia: {needle}" if ui_pl else f"Tool not found: {needle}")
        return
    mentions = db.mentions(tool["url_norm"])
    print(f"\n{tool['name']} — {tool['url']}")
    if ui_pl:
        print(
            f"  {len(mentions)} list, {tool.get('owners_count', 0)} niezależnych autorów, "
            f"score {tool.get('score', 0):.1f}, lang {tool.get('lang') or '?'}"
        )
    else:
        print(
            f"  {len(mentions)} lists, {tool.get('owners_count', 0)} independent owners, "
            f"score {tool.get('score', 0):.1f}, lang {tool.get('lang') or '?'}"
        )
    for mention in mentions[:40]:
        print(f"  - {mention['source_repo']:<45} {mention['section']}")


def cmd_why(db, needle):
    ui_pl = cli_is_pl()
    tool = db.get_tool_by_url(needle) or db.tool_by_name(needle)
    if not tool:
        print(f"Nie znaleziono narzędzia: {needle}" if ui_pl else f"Tool not found: {needle}")
        return
    detail = db.explain(tool)
    print(f"\n{tool['name']} — score {detail['score']:.1f}")
    print(f"  {'niedoceniane' if ui_pl else 'underrated'}: {detail['underrated']:.1f}")
    print("  rozkład:" if ui_pl else "  breakdown:")
    for key, value, weight, points in detail["rows"]:
        label = "waga" if ui_pl else "weight"
        unit = "pkt" if ui_pl else "pts"
        print(f"    {key:<11} {value:>6.2f} × {label} {weight:.2f} = {points:>5.1f} {unit}")
    print(f"  {'listy' if ui_pl else 'lists'} ({len(detail['mentions'])}):")
    for mention in detail["mentions"][:10]:
        print(f"    - {mention['source_repo']}")


def cmd_evidence(db, needle):
    pl = cli_is_pl()
    tool = db.get_tool_by_url(needle) or db.tool_by_name(needle)
    if not tool:
        print(f"Nie znaleziono narzędzia: {needle}" if pl else f"Tool not found: {needle}")
        return
    detail = db.explain(tool)
    mentions = detail["mentions"]
    owners = tool.get("owners_count", 0)
    print(f"\n{tool['name']} — {tool.get('url','')}")
    print(("Dowód / provenance (fakty):" if pl else "Evidence / provenance (facts):"))
    print(f"  score: {detail['score']:.1f} | stars: {int(tool.get('tool_stars') or 0)} | lists: {int(tool.get('lists_count') or 0)} | owners: {int(owners or 0)}")
    print(f"  lang: {tool.get('lang') or '?'} | platform: {tool.get('platform') or '-'} | domain: {tool.get('domain') or '-'}")
    if tool.get('description'):
        print(f"  desc: {tool.get('description')[:180]}")
    print(("  Wzmianki w listach:" if pl else "  Mentions in lists:"))
    limit = 80
    for m in mentions[:limit]:
        repo = m['source_repo']
        clones = db.list_clones(repo)
        flags = []
        for c in clones[:2]:
            if c.get('kind') == 'kopia':
                flags.append(("copy of " + c.get('other','?')) if not pl else ("kopia " + c.get('other','?')))
            elif c.get('kind') == 'fork':
                flags.append(("fork/" + c.get('direction','')) + ":" + c.get('other','?'))
        flag_txt = f"  [{' ; '.join(flags)}]" if flags else ""
        sec = m.get('section') or '—'
        print(f"    - {repo} | section: {sec}{flag_txt}")
    if len(mentions) > limit:
        rest = len(mentions) - limit
        print((f"    ... +{rest} więcej (pełna lista: awesome mentions {needle})") if pl else (f"    ... +{rest} more (full list: awesome mentions {needle})"))
    print(("  Uwaga: to ślad źródeł, nie rekomendacja." if pl else "  Note: this is source evidence, not a recommendation."))


def cmd_underrated(db, limit=20, lang=None, platform=None):
    ui_pl = cli_is_pl()
    print("\nNiedoceniane (dobra jakość, mało gwiazdek):" if ui_pl else "\nUnderrated (good quality, few stars):")
    print_tools(db.underrated(limit=limit, lang=lang, platform=platform), limit, show_url=False)


def cmd_gems(db, limit=20, lang=None):
    ui_pl = cli_is_pl()
    print("\nUkryte perełki:" if ui_pl else "\nHidden gems:")
    print_tools(db.gems(limit=limit, lang=lang), limit, show_url=False)


def cmd_info(db, repo_db, curator, name):
    ui_pl = cli_is_pl()
    tool = db.get_tool_by_url(name) or db.tool_by_name(name)
    if not tool:
        print(f"Nie znaleziono narzędzia: {name}" if ui_pl else f"Tool not found: {name}")
        return
    print(f"\n{tool['name']}")
    print(f"  URL: {tool['url']}")
    print(f"  {'Opis' if ui_pl else 'Description'}: {tool.get('description') or '-'}")
    print(f"  {'Język' if ui_pl else 'Language'}: {tool.get('lang') or '?'}")
    if tool.get("platform"):
        print(f"  {'Platforma' if ui_pl else 'Platform'}: {tool['platform']}")
    if tool.get("domains"):
        print(f"  {'Domeny' if ui_pl else 'Domains'}: {tool['tags']}")
    print(f"  {'Sekcja' if ui_pl else 'Section'}: {tool.get('section') or 'Other'}")
    if tool.get("subsection"):
        print(f"  {'Podsekcja' if ui_pl else 'Subsection'}: {tool['subsection']}")
    print(f"  {'Lista' if ui_pl else 'List'}: {tool.get('source_repo')} ({tool.get('source_stars', 0)}★)")
    print(f"  {'Własne gwiazdki' if ui_pl else 'Own stars'}: {tool.get('tool_stars', 0)}")
    if ui_pl:
        print((f"  W listach: {tool.get('lists_count', 0)} (autorów: {tool.get('owners_count', 0)})") if ui_pl else (f"  On lists: {tool.get('lists_count', 0)} (owners: {tool.get('owners_count', 0)})"))
    else:
        print(f"  On lists: {tool.get('lists_count', 0)} (owners: {tool.get('owners_count', 0)})")
    if tool.get("clones_skipped"):
        if ui_pl:
            print((f"  Pominięto kopie list: {tool['clones_skipped']} (nie liczą się do zgody kuratorów)") if ui_pl else (f"  Skipped list copies: {tool['clones_skipped']} (not counted toward curator consensus)"))
        else:
            print(f"  Skipped list copies: {tool['clones_skipped']} (not counted toward curator consensus)")
    print(f"  Score: {tool.get('score', 0):.1f} | {'niedoceniane' if ui_pl else 'underrated'}: {tool.get('underrated', 0):.1f}")
    if tool.get("alive") is True:
        print("  Link: żywy" if ui_pl else "  Link: alive")
    elif tool.get("alive") is False:
        print(f"  Link: {'martwy' if ui_pl else 'dead'} ({tool.get('alive_reason')})")
    method = curator.detect_install_method(tool)
    print(f"  {'Instalacja' if ui_pl else 'Install'}: {method or ('brak automatycznej metody' if ui_pl else 'no automatic method')}")
    repo = repo_db.get_repo(tool.get("source_repo", ""))
    if repo:
        report = assess_repo(repo)
        print(f"  {'Sygnały listy' if ui_pl else 'List signals'}: {report['status']}")
        for item in report["attention"]:
            print(f"    ! {item}")
    print("  Przed instalacją przejrzyj repozytorium i jego instrukcję." if ui_pl else "  Review the repository and its instructions before installing.")


def cmd_demo(repo_db, tools_db):
    ui_pl = cli_is_pl()
    print("\n=== Awesome Core — demo offline ===")
    stats = tools_db.stats()
    if not stats["total"]:
        print("Brak lokalnych danych: ./download.sh awesome-list && python3 extract_tools.py" if ui_pl else "No local data: ./download.sh awesome-list && python3 extract_tools.py")
        return
    if ui_pl:
        pl = cli_is_pl()
        print((f"Narzędzia: {stats['total']} | list: {stats['lists']} | języki: {stats['langs']}") if pl else (f"Tools: {stats['total']} | lists: {stats['lists']} | languages: {stats['langs']}"))
        print("\n1) Szukanie OSINT:")
    else:
        print(f"Tools: {stats['total']} | lists: {stats['lists']} | languages: {stats['langs']}")
        print("\n1) OSINT search:")
    print_tools(tools_db.search("osint", limit=3), 3, show_url=False)
    print("\n2) PowerShell on Windows:" if not ui_pl else "\n2) PowerShell pod Windows:")
    print_tools(
        tools_db.search("powershell", limit=3, lang="PowerShell", platform="windows"),
        3, show_url=False,
    )
    print("\n3) Zgodność kuratorów (najwięcej niezależnych list):" if ui_pl else "\n3) Curator consensus (most independent lists):")
    print_tools(tools_db.top_consensus(limit=3), 3, show_url=False)
    print("\n4) Niedoceniane perełki:" if ui_pl else "\n4) Underrated gems:")
    print_tools(tools_db.underrated(limit=3), 3, show_url=False)
    print("\nDalej: ./awesome why <nazwa> | ./awesome langs | ./awesome tui" if ui_pl else "\nNext: ./awesome why <name> | ./awesome langs | ./awesome tui")


def cmd_repos(db, query):
    ui_pl = cli_is_pl()
    print(f"\n{'Szukaj list' if ui_pl else 'Search lists'}: {query}")
    results = db.search(query, limit=20)
    print(f"{'Znaleziono' if ui_pl else 'Found'}: {len(results)}\n")
    for i, (repo, _matches) in enumerate(results, 1):
        print(f"  {i:2d}. {repo['full_name']}  {repo['stars']}★  {repo.get('language') or '?'}")
        if repo.get("description"):
            print(f"      {repo['description'][:90]}")
        print(f"      {'jakość' if ui_pl else 'quality'} {repo.get('quality', 0):.2f} | {repo.get('unique_tool_count', 0)} {'narzędzi' if ui_pl else 'tools'}")


def cmd_random(db):
    ui_pl = cli_is_pl()
    tools = db.random(5)
    print("\nLosowe narzędzia:" if ui_pl else "\nRandom tools:")
    print_tools(tools, 5)


def cmd_audit(db, name, online=False):
    ui_pl = cli_is_pl()
    repo = db.get_repo(name)
    if not repo and not online:
        print(f"Nie znaleziono listy: {name}" if ui_pl else f"List not found: {name}")
        return
    if online:
        token = github_token()
        if not token:
            print("Brak tokena. Ustaw GITHUB_TOKEN albo zaloguj gh CLI." if ui_pl else "No token. Set GITHUB_TOKEN or log in with gh CLI.")
            return
        try:
            report = audit_repo(name, token)
        except (RuntimeError, ValueError) as exc:
            print(f"Audyt online nieudany: {exc}" if ui_pl else f"Online audit failed: {exc}")
            return
    else:
        report = assess_repo(repo)
    print(f"\n{'Ocena sygnałów' if ui_pl else 'Signal assessment'}: {name}")
    print(f"  Status: {report['status']}")
    for item in report["info"]:
        print(f"    - {item}")
    for item in report["attention"]:
        print(f"    ! {item}")
    print("  To są wskazówki, nie ocena złośliwości." if ui_pl else "  These are hints, not a malware verdict.")


def cmd_watch(args):
    ui_pl = cli_is_pl()
    if not args or (args[0] != "list" and len(args) < 2):
        print("Użycie: awesome watch add|list|check|remove [owner/repo]" if ui_pl else "Usage: awesome watch add|list|check|remove [owner/repo]")
        return
    watcher = RepoWatcher()
    action = args[0]
    name = args[1] if len(args) > 1 else None
    try:
        if action == "add" and name:
            watcher.add(name)
            print((f"Dodano do obserwowanych: {name}") if ui_pl else f"Added to watch list: {name}")
        elif action == "remove" and name:
            print(("Usunięto." if watcher.remove(name) else "Repo nie było obserwowane.") if ui_pl else ("Removed." if watcher.remove(name) else "Repo was not watched."))
        elif action == "list":
            for entry in watcher.list() or []:
                snapshot = entry.get("snapshot") or {}
                print(f"{entry['repo']} — {snapshot.get('checked_at', 'jeszcze nie sprawdzano' if ui_pl else 'not checked yet')}")
        elif action == "check" and name:
            token = github_token()
            if not token:
                print("Brak tokena." if ui_pl else "No token.")
                return
            snapshot, changes = watcher.check(name, token)
            if ui_pl:
                pl = cli_is_pl()
                print((f"Sprawdzono {name}: {snapshot['stars']}★, {snapshot['forks']} forków") if pl else (f"Checked {name}: {snapshot['stars']}★, {snapshot['forks']} forks"))
            else:
                print(f"Checked {name}: {snapshot['stars']}★, {snapshot['forks']} forks")
            for field, change in changes.items():
                print(f"  {field}: {change['old']} -> {change['new']}")
        else:
            print("Użycie: awesome watch add|list|check|remove [owner/repo]" if ui_pl else "Usage: awesome watch add|list|check|remove [owner/repo]")
    except (RuntimeError, ValueError) as exc:
        print(f"Watcher: {exc}")


def cmd_stats(repo_db, tools_db, curator):
    ui_pl = cli_is_pl()
    stats = tools_db.stats()
    repo_stats = {"total": len(repo_db.repos)}
    curator_stats = curator.get_stats()
    print("\nStatystyki:" if ui_pl else "\nStatistics:")
    print(f"  {'Listy' if ui_pl else 'Lists'}: {repo_stats.get('total', 0)}")
    print(f"  {'Narzędzia' if ui_pl else 'Tools'}: {stats['total']}")
    mentions = tools_db.conn.execute('SELECT COUNT(*) FROM tool_mentions').fetchone()[0]
    print(f"  {'Wzmianki w listach' if ui_pl else 'List mentions'}: {mentions}")
    print(f"  {'Języki' if ui_pl else 'Languages'}: {stats['langs']} | {'sekcje' if ui_pl else 'sections'}: {stats['sections']}")
    print(f"  {'Z opisem' if ui_pl else 'With description'}: {stats['with_desc']} ({stats['with_desc'] * 100 // max(1, stats['total'])}%)")
    print(f"  {'Linki' if ui_pl else 'Links'}: {'żywe' if ui_pl else 'alive'} {stats['alive']} | {'martwe' if ui_pl else 'dead'} {stats['dead']} | {'nie sprawdzone' if ui_pl else 'unchecked'} {stats['unchecked']}")
    print(f"  {'Z metadanymi GitHub (prawdziwe gwiazdki/język)' if ui_pl else 'With GitHub metadata (real stars/language)'}: {stats['with_meta']}")
    print(f"  {'Kolekcje' if ui_pl else 'Collections'}: {curator_stats.get('collections', 0)} | {'zainstalowane' if ui_pl else 'installed'}: {curator_stats.get('installed', 0)}")
    print("\n  Top languages:" if not ui_pl else "\n  Top języki:")
    for lang, count in tools_db.langs(min_count=50, limit=8):
        print(f"    {count:>7}  {lang}")
    print("\n  Top platforms:" if not ui_pl else "\n  Top platformy:")
    for platform, count in tools_db.platforms(min_count=100, limit=6):
        print(f"    {count:>7}  {platform}")


def cmd_top(repo_db, n=10):
    print(f"\nTop {n} list wg gwiazdek:")
    for i, repo in enumerate(repo_db.top_repos(n, sort_by="stars"), 1):
        print(f"  {i:2d}. {repo['full_name']}  {repo['stars']}★  {repo.get('language') or '?'}")


def cmd_install(curator, tool_name):
    ui_pl = cli_is_pl()
    result = curator.install_tool(tool_name)
    if result["status"] == "installed":
        print((f"Zainstalowano: {result['path']}" if ui_pl else f"Installed: {result['path']}"))
    elif result["status"] == "already_installed":
        print((f"Już zainstalowane: {result['path']}" if ui_pl else f"Already installed: {result['path']}"))
    else:
        print((f"Błąd: {result.get('message')}" if ui_pl else f"Error: {result.get('message')}"))


def cmd_uninstall(curator, tool_name):
    ui_pl = cli_is_pl()
    result = curator.uninstall_tool(tool_name)
    if result["status"] == "uninstalled":
        print("Odinstalowano." if ui_pl else "Uninstalled.")
    else:
        print((f"Błąd: {result.get('message')}" if ui_pl else f"Error: {result.get('message')}"))


def cmd_installed(curator):
    ui_pl = cli_is_pl()
    installed = curator.list_installed()
    if not installed:
        print("\nBrak zainstalowanych narzędzi." if ui_pl else "\nNo installed tools.")
        return
    print((f"\nZainstalowane ({len(installed)}):") if ui_pl else f"\nInstalled ({len(installed)}):")
    for name, info in installed.items():
        print(f"  {name} — {info['method']} — {info['path']}")


def cmd_collections(curator):
    ui_pl = cli_is_pl()
    colls = curator.list_collections()
    if not colls:
        print("\nBrak kolekcji." if ui_pl else "\nNo collections.")
        return
    print((f"\nKolekcje ({len(colls)}):") if ui_pl else f"\nCollections ({len(colls)}):")
    for name, info in colls.items():
        print(f"  {name} ({info['tool_count']} {'narzędzi' if ui_pl else 'tools'}) — {info['description']}")


def cmd_collection(curator, name):
    ui_pl = cli_is_pl()
    tools = curator.get_collection_tools(name)
    if not tools:
        print((f"\nKolekcja '{name}' nie istnieje lub jest pusta.") if ui_pl else f"\nCollection '{name}' does not exist or is empty.")
        return
    coll = curator.collections.get(name, {})
    print(f"\n{coll.get('description') or name} ({len(tools)}):")
    print_tools(tools, 100, show_url=False)


FLASK_HINT = r"""Web UI needs Flask, but this Python doesn't have it.

  python3 -m venv .venv
  source .venv/bin/activate
  pip install flask

PowerShell:
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install flask

Then: ./awesome web

If .venv already exists:
  .venv/bin/python -m cli.awesome_cli web"""


def cmd_web(port=None, background=False):
    # Nie każemy użytkownikowi wpisywać venv/activate/pip. Brakuje flaska?
    # Tworzymy środowisko sami i mówimy co robimy. Dopiero gdy się nie uda,
    # pokazujemy instrukcję ręczną.
    from core import bootstrap

    if bootstrap.relaunch_with_flask():
        return
    import importlib.util
    if importlib.util.find_spec("flask") is None:
        print(FLASK_HINT)
        return
    sys.path.insert(0, str(BASE_DIR / "web"))
    from app import app

    if port is None:
        port = _free_port()
    ui_pl = cli_is_pl()
    url = f"http://localhost:{port}"
    print(f"{'Uruchamiam Flask na' if ui_pl else 'Starting Flask at'} {url}")
    if background:
        log_path = BASE_DIR / "data" / "web.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        pid = os.fork()
        if pid > 0:
            print((f"Działa w tle (PID {pid}). Log: {log_path}") if ui_pl else (f"Running in background (PID {pid}). Log: {log_path}"))
            print((f"Zatrzymaj: kill {pid}") if ui_pl else (f"Stop: kill {pid}"))
            return
        # child: detach stdio to log
        with open(log_path, "ab") as logf:
            os.dup2(logf.fileno(), 1)
            os.dup2(logf.fileno(), 2)
        try:
            devnull = os.open(os.devnull, os.O_RDONLY)
            os.dup2(devnull, 0)
            os.close(devnull)
        except OSError:
            pass
    app.run(debug=False, port=port)


def _free_port(default=5001):
    import socket

    for candidate in range(default, default + 50):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    return default


def cmd_tui():
    from cli.tui import run_tui

    run_tui()


def cmd_fetch(repo_str):
    from core import store
    ui_pl = cli_is_pl()

    if "/" not in repo_str:
        print("Użycie: awesome fetch owner/repo" if ui_pl else "Usage: awesome fetch owner/repo")
        return
    owner, name = repo_str.split("/", 1)
    full = f"{owner}/{name}"
    readme_file = README_DIR / f"{owner}__{name}.md"
    if readme_file.exists():
        print(f"{'Już pobrane' if ui_pl else 'Already downloaded'}: {full}")
        return
    readme_file.parent.mkdir(parents=True, exist_ok=True)
    for branch in ("main", "master"):
        result = subprocess.run(
            ["curl", "-f", "-s", "-o", str(readme_file), "-w", "%{http_code}", "-L",
             f"https://raw.githubusercontent.com/{full}/{branch}/README.md"],
            capture_output=True, text=True, timeout=30,
        )
        if result.stdout.strip() == "200":
            index = json.loads(INDEX_FILE.read_text(encoding="utf-8")) if INDEX_FILE.exists() else {}
            index[full] = {"owner": owner, "name": name, "readme_downloaded": True}
            INDEX_FILE.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
            conn = store.connect()
            store.upsert_repo(conn, full, {"readme_downloaded": True})
            store.mark_readme(conn, full, True)
            conn.close()
            print((f"Pobrano: {full} — przebuduj bazę: python3 extract_tools.py" if ui_pl else f"Downloaded: {full} — rebuild DB: python3 extract_tools.py"))
            return
        if readme_file.exists():
            readme_file.unlink()
    print((f"Błąd: nie znaleziono README dla {full}" if ui_pl else f"Error: README not found for {full}"))


def cmd_topic(topic, sort="stars", wide=True, limit=None):
    """Pobiera listy. --wide = kilka zapytań (limit GitHuba to 1000 wyników).

    Cała logika jest w core/fetcher.py (Python), bo bash + jq nie działały
    na Windowsie. Ten sam kod obsługuje ./download.sh, więc nie ma dwóch
    prawd do utrzymania.
    """
    from core import fetcher
    ui_pl = cli_is_pl()

    print((f"Pobieram topic: {topic}" + (" (kilka zapytań)" if wide else "")) if ui_pl else (f"Downloading topic: {topic}" + (" (multiple queries)" if wide else "")))
    result = fetcher.download(
        topic=topic, wide=wide, sort=sort, limit=limit, data_dir=BASE_DIR / "data")
    if len(result) == 5:
        status, new, skipped, missing, deferred = result
    else:
        status, new, skipped, missing = result
        deferred = 0
    if status != 0:
        print((f"Pobieranie zakończone z kodem {status} — `./awesome status` powie, co zostało.") if ui_pl else (f"Download finished with code {status} — `./awesome status` will show what's left."))
    if deferred:
        print((f"Odroczono {deferred} list (retry_after po błędach/404).") if ui_pl else (f"Deferred {deferred} lists (retry_after after errors/404)."))
    print(("Gotowe. Następny krok: ./awesome build   (potem ./awesome backfill)") if ui_pl else ("Done. Next step: ./awesome build   (then ./awesome backfill)"))


def cmd_build(export=None):
    args = [sys.executable, str(BASE_DIR / "extract_tools.py")]
    if export:
        args.extend(["--export", export])
    return subprocess.run(args, cwd=str(BASE_DIR), check=False).returncode


def _flag(args, name):
    """Wartość flagi albo None — bez awarii na dziwnym wejściu."""
    if name not in args:
        return None
    index = args.index(name)
    return args[index + 1] if index + 1 < len(args) else None


def _int_arg(value, default, minimum=None):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None:
        n = max(minimum, n)
    return n


def _flag_int(args, name, default=None):
    if name not in args:
        return default
    index = args.index(name)
    if index + 1 < len(args):
        try:
            return int(args[index + 1])
        except ValueError:
            return default
    return default


def _limit_from(args, default=20):
    """--limit N albo pozycyjna liczba. Śmieciowe wejście → default, nie wyjątek.

    Wcześniej "awesome lists --limit 5" kończyło się tracebackiem, a to jest
    dokładnie ten rodzaj błędu, przez który porzuca się narzędzie.
    """
    value = _flag(args, "--limit")
    if value is None:
        positional = [a for a in args if not a.startswith("-")]
        value = positional[0] if positional else None
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        if value is not None:
            pl = cli_is_pl()
            print((f"Nie rozumiem '{value}' jako liczby — używam {default}.") if pl else (f"Don't understand '{value}' as a number — using {default}."))
        return default


def _flag_value(args, name, stop_at_flags=True):
    """Wartość po --name; przy stop_at_flags kończy na kolejnym --flag."""
    if name not in args:
        return None
    index = args.index(name)
    values = []
    for item in args[index + 1:]:
        if stop_at_flags and item.startswith("--"):
            break
        values.append(item)
    return " ".join(values) or None


def cmd_shortlist(tools_db, args):
    """Twoja własna lista: add / rm / list / emit."""
    from core.shortlist import Shortlist

    ui_pl = cli_is_pl()
    shortlist = Shortlist(BASE_DIR / "data")
    action = args[0] if args else "list"
    rest = args[1:]

    if action in {"list", "show", ""}:
        entries = shortlist.items()
        if not entries:
            print("\nTwoja lista jest pusta. Dodaj narzędzie:\n  ./awesome shortlist add nmap --note \"do skanowania\"" if ui_pl else
                  "\nYour list is empty. Add a tool:\n  ./awesome shortlist add nmap --note \"for scanning\"")
            return
        print(f"\n{'Twoja lista' if ui_pl else 'Your list'} ({len(entries)}):\n")
        for index, entry in enumerate(entries, 1):
            tool = entry.get("tool") or {}
            name = tool.get("name") or entry["url_norm"]
            stars = tool.get("tool_stars") or 0
            lang = tool.get("lang") or "?"
            flag = "" if entry["in_db"] else ("  (nie ma już w bazie)" if ui_pl else "  (no longer in DB)")
            note = f"\n      {'notatka' if ui_pl else 'note'}: {entry['note']}" if entry["note"] else ""
            print(f"  {index:2d}. {name}{flag}")
            print(f"      {lang} · ⭐{stars:,} · {'dodane' if ui_pl else 'added'} {entry['added_at'][:10]}{note}")
            print(f"      {tool.get('url') or entry['url_norm']}")

    elif action in {"add", "keep"}:
        if not rest:
            print("Użycie: awesome shortlist add <nazwa|url> [--note \"...\"]" if ui_pl else "Usage: awesome shortlist add <name|url> [--note \"...\"]")
            return
        needle = rest[0]
        note = _flag_value(rest, "--note") or _flag_value(rest, "--notatka") or ""
        tool = tools_db.get_tool_by_url(needle) or tools_db.tool_by_name(needle)
        if not tool:
            print(f"{'Nie znaleziono narzędzia' if ui_pl else 'Tool not found'}: {needle}")
            print("Podaj nazwę albo URL, np. ./awesome shortlist add nmap" if ui_pl else "Provide a name or URL, e.g. ./awesome shortlist add nmap")
            return
        status, message = shortlist.add(tool, note)
        print(f"{message}: {tool['name']}")
        if status == "added":
            print(f"  {tool.get('url')}")
            print((f"  lista ma już {shortlist.count()} pozycji — `awesome shortlist emit` zrobi z tego Markdown")
                  if ui_pl else
                  (f"  list now has {shortlist.count()} items — `awesome shortlist emit` will generate Markdown"))

    elif action in {"rm", "remove", "del"}:
        if not rest:
            print("Użycie: awesome shortlist rm <nazwa|url>" if ui_pl else "Usage: awesome shortlist rm <name|url>")
            return
        needle = rest[0]
        tool = tools_db.get_tool_by_url(needle) or tools_db.tool_by_name(needle)
        identity = tool["url_norm"] if tool else needle
        if shortlist.remove(identity):
            print((f"Usunięto z twojej listy: {tool['name'] if tool else needle}") if ui_pl else (f"Removed from your list: {tool['name'] if tool else needle}"))
        else:
            print("Nie było tego na liście." if ui_pl else "Item was not on the list.")

    elif action in {"emit", "md", "markdown"}:
        title = _flag_value(rest, "--title") or ("Moja lista narzędzi" if ui_pl else "My tool list")
        out = None
        if "--out" in rest:
            out = rest[rest.index("--out") + 1]
            if out.endswith(".json"):
                text = shortlist.to_json(out)
                print(f"{'Zapisano JSON' if ui_pl else 'Saved JSON'}: {out}")
                return
        group_by = "lang"
        if "--group" in rest:
            group_by = rest[rest.index("--group") + 1]
        text = shortlist.to_markdown(title=title, out_path=out, group_by=group_by)
        if out:
            print(f"{'Zapisano Markdown' if ui_pl else 'Saved Markdown'}: {out}")
            print("Wklej tę treść do swojej awesome list na GitHubie." if ui_pl else "Paste this into your awesome list on GitHub.")
        else:
            print()
            print(text)

    else:
        if ui_pl:
            print("Użycie: awesome shortlist [list|add|rm|emit] [opcje]")
            print("  --note \"...\"   notatka przy add")
            print("  --out plik.md      zapisz zamiast wypisywać")
            print("  --group lang|platform|domain|section")
            print("  --title \"Moja lista\"")
        else:
            print("Usage: awesome shortlist [list|add|rm|emit] [options]")
            print("  --note \"...\"   note for add")
            print("  --out file.md      save instead of printing")
            print("  --group lang|platform|domain|section")
            print("  --title \"My list\"")


def cmd_mcp(args):
    """Serwer MCP po stdio — lokalny katalog dla agentów (read-only, offline)."""
    from core import mcp

    return mcp.main(args)


def cmd_clones(tools_db, args):
    """Kopie i forki awesome list — i co z tego wynika dla rankingu."""
    pl = cli_is_pl()
    overlap = _flag_value(args, "--min-overlap")
    threshold = float(overlap) if overlap else 0.8
    report = tools_db.clones_report(
        min_shared=_flag_int(args, "--min-shared", 20) or 20,
        threshold=threshold,
    )
    print("\nKopie i forki awesome list\n" if pl else "\nAwesome list copies and forks\n")
    print((f"  kopie treści (próg {threshold:.0%}): {report['copy_pairs']} par, {report['clone_lists']} list") if pl else
          (f"  content copies (threshold {threshold:.0%}): {report['copy_pairs']} pairs, {report['clone_lists']} lists"))
    if threshold < 0.8:
        print("  (to tylko podgląd — consensus zawsze liczony z progiem 80%)" if pl else "  (preview only — consensus always uses 80% threshold)")
    print((f"  forki repozytoriów:                     {report['fork_pairs']} ({report['fork_lists']} list)") if pl else
          (f"  repo forks:                            {report['fork_pairs']} ({report['fork_lists']} lists)"))
    if report["lists_without_parent"]:
        print((f"  forki bez wskazanego rodzica:          {report['lists_without_parent']}") if pl else
              (f"  forks without known parent:            {report['lists_without_parent']}"))

    if report["copies"]:
        print("\nKopie treści:" if pl else "\nContent copies:")
        for row in report["copies"][:20]:
            flag = (" (ten sam autor)" if row["same_owner"] else "") if pl else (" (same owner)" if row["same_owner"] else "")
            print((f"  {row['shared']:>5} wspólnych ({row['overlap']:.0%})  {row['clone']}  →  {row['canonical']}{flag}") if pl else
                  (f"  {row['shared']:>5} shared ({row['overlap']:.0%})  {row['clone']}  →  {row['canonical']}{flag}"))

    if report["forks"]:
        print("\nForki list (rodzic → fork):" if pl else "\nList forks (parent → fork):")
        for row in report["forks"][:25]:
            print(f"  {row['canonical']:<46} → {row['clone']:<44} {row['tools']} {'narzędzi' if pl else 'tools'}")

    if pl:
        print("\nCo to zmienia: wzmianki z kopii i forków są w bazie, ale NIE liczą się")
        print("do zgody kuratorów (lists_count) — inaczej trzy kopie udawałyby trzy opinie.")
        print("Sprawdź konkretne narzędzie: ./awesome why <nazwa>")
    else:
        print("\nWhat this means: mentions from copies/forks stay in DB, but do NOT count")
        print("toward curator consensus (lists_count) — otherwise three copies would fake three opinions.")
        print("Check a specific tool: ./awesome why <name>")


def cmd_status(args=None):
    from core import status as status_mod

    args = args or []
    lang = cli_lang(args)
    msg = "Odczytuję stan lokalnej bazy..." if lang == "pl" else "Reading local database status..."
    print(msg, flush=True)
    current = status_mod.collect(BASE_DIR / "data", lang=lang)
    for line in status_mod.render(current, lang=lang):
        print(line)

    prev = status_mod.load_snapshot(BASE_DIR / "data")
    if prev and current.get("ready"):
        diff = status_mod.diff_snapshot(current, prev, lang=lang)
        if diff:
            print()
            for line in diff:
                print(line)

    if "--no-save" not in args and current.get("ready"):
        path = status_mod.save_snapshot(current, BASE_DIR / "data")
        if path and "--quiet" not in args:
            msg = "Snapshot zapisany" if lang == "pl" else "Snapshot saved"
            print(f"\n{msg}: {path}")


REQUIRED_TOOLS = [
    ("python3", "Python 3.8+ — sam program"),
    # gh NIE jest wymagane. Bez niego program rozmawia z GitHubem przez HTTPS
    # (core/api.py) — wolniej, bo bez logowania, ale działa. Wymaganie gh
    # blokowało ludzi na czystej maszynie, a to była ostatnia ręczna czynność
    # między sklonowaniem repo a pierwszym wynikiem.
    # jq i curl były wymagane dla download.sh. Od kiedy pobieranie jest
    # w Pythonie (core/fetcher.py), wymaganie ich tylko blokowało ludzi —
    # szczególnie na Windowsie, gdzie jq i curl często nie ma w PATH.
]


def _start_steps(pl=True):
    if pl:
        return [
            ("download", "Pobieram awesome listy z GitHuba", "5–15 min (jeśli już masz, szybciej)"),
            ("build", "Buduję bazę z pobranych plików", "ok. 2 min"),
            ("backfill", "Uzupełniam gwiazdki i języki list", "ok. 1 min"),
        ]
    return [
        ("download", "Downloading awesome lists from GitHub", "5–15 min (faster if you already have them)"),
        ("build", "Building database from downloaded files", "~2 min"),
        ("backfill", "Filling list stars and languages", "~1 min"),
    ]


START_STEPS = _start_steps(True)


def check_requirements():
    """Zwraca listę problemów (pusta = wszystko OK)."""
    import shutil
    ui_pl = cli_is_pl()

    problems = []
    for tool, hint in REQUIRED_TOOLS:
        if not shutil.which(tool):
            problems.append((f"brakuje '{tool}' — {hint}") if ui_pl else (f"missing '{tool}' — {hint}"))
    if not shutil.which("python3") or sys.version_info < (3, 8):
        problems.append("za stary Python — potrzebne 3.8 lub nowsze" if ui_pl else "Python too old — 3.8+ required")
    return problems


def cmd_doctor():
    """"coś nie działa" → jedna komenda z gotową odpowiedzią."""
    from core import doctor
    ui_pl = cli_is_pl()

    print("\nSprawdzam środowisko:\n" if ui_pl else "\nChecking environment:\n")
    points = doctor.run()
    marks = {"ok": "OK  ", "warn": "UWAGA" if ui_pl else "WARN", "fail": "BŁĄD" if ui_pl else "FAIL"}
    for point in points:
        print(f"  [{marks[point['status']]}] {point['name']}: {point['detail']}")
        if point["action"]:
            print(f"          → {point['action']}")
    broken = [p for p in points if p["status"] == "fail"]
    if broken:
        print((f"\n{len(broken)} rzeczy do naprawienia. Kolejność jak wyżej — po każdej poprawce `./awesome doctor` powie, co dalej.") if ui_pl else
              (f"\n{len(broken)} things to fix. Follow the order above — after each fix `./awesome doctor` will tell you what's next."))
        return 1
    warnings = [p for p in points if p["status"] == "warn"]
    print(("\nWszystko działa." + (f" {len(warnings)} rzeczy da się przyspieszyć (patrz wyżej)." if warnings else "")) if ui_pl else
          ("\nEverything works." + (f" {len(warnings)} things can be improved (see above)." if warnings else "")))
    print("\nDo zgłoszenia błędu wklej to (bez sekretów):\n" if ui_pl else "\nTo report a bug, paste this (no secrets):\n")
    print(doctor.summary(points))
    return 0


def cmd_start(args):
    """Pierwsze uruchomienie: wszystko po kolei, po ludzku."""
    from core import status as status_mod
    from core import store

    data_dir = BASE_DIR / "data"
    pl = cli_is_pl()
    print("Sprawdzam lokalną bazę..." if pl else "Checking local database...", flush=True)
    gotowe = False
    readmes = 0
    if store.db_ready(data_dir):
        conn = store.connect(data_dir, read_only=True)
        try:
            gotowe = conn.execute("SELECT 1 FROM tools LIMIT 1").fetchone() is not None
        finally:
            conn.close()
        if gotowe:
            readmes = sum(1 for _ in README_DIR.glob("*.md"))

    ui_pl = cli_is_pl()
    print("=" * 66)
    print(" Awesome Core" if gotowe else (" Awesome Core — pierwsze uruchomienie" if ui_pl else " Awesome Core — first run"))
    print("=" * 66)

    problems = check_requirements()
    if problems:
        print("\nNie mogę jeszcze zacząć, bo brakuje kilku rzeczy:\n" if ui_pl else "\nCan't start yet, some things are missing:\n")
        for problem in problems:
            print(f"  ✗ {problem}")
        if ui_pl:
            print("\nNa Linuksie zwykle wystarczy:")
            print("  sudo apt install python3           # albo: sudo dnf install python3")
            print("  gh auth login                      # logowanie do GitHuba")
            print("\nSprawdź potem: gh --version")
            print("Nie potrzebujesz jq ani curl — pobieranie jest w Pythonie.")
        else:
            print("\nOn Linux this is usually enough:")
            print("  sudo apt install python3           # or: sudo dnf install python3")
            print("  gh auth login                      # GitHub login")
            print("\nThen check: gh --version")
            print("You don't need jq or curl — downloads are done in Python.")
        return 1

    # Baza gotowa = nie ciągniemy list od nowa. „start" ma włączać narzędzie,
    # a nie przebudowywać katalog przy każdym kliknięciu. Odświeżanie to
    # osobna komenda: ./awesome refresh.
    if gotowe and "--full" not in args and "--rebuild" not in args:
        print("\nBaza już gotowa. Pomijam pobieranie i build." if ui_pl else "\nDatabase is already ready. Skipping download and build.")
        print("Odświeżyć dane: ./awesome download && ./awesome build" if ui_pl else "Refresh data: ./awesome download && ./awesome build")

    steps = list(_start_steps(ui_pl)) if not gotowe or "--rebuild" in args else []
    if "--full" in args:
        steps.append(("enrich", "Pobieram metadane repozytoriów narzędzi" if ui_pl else "Fetching tool repository metadata",
                      "30–60 min"))
        steps.append(("build", "Przebudowuję bazę z nowymi gwiazdkami" if ui_pl else "Rebuilding database with new stars", "~2 min" if ui_pl else "~2 min"))
    elif readmes and not gotowe:
        print(("\n(Podpowiedź: ./awesome start --full zrobi też metadane narzędzi, ale to 30–60 min.)") if ui_pl else
              ("\n(Hint: ./awesome start --full also fetches tool metadata, but it takes 30–60 min.)"))
    if "--skip-download" in args:
        steps = [step for step in steps if step[0] != "download"]
        print((f"\nPominam pobieranie (masz już {readmes} plików README lokalnie).") if ui_pl else (f"\nSkipping download (you already have {readmes} local README files)."))

    if not steps:
        return cmd_web(None)

    print("\nPlan (nic nie działa w tle, widzisz postęp na każdym kroku):\n" if ui_pl else "\nPlan (nothing runs in background, you see progress at each step):\n")
    for index, (_key, label, how_long) in enumerate(steps, 1):
        print(f"  {index}. {label}  [{how_long}]")
    print("\nZaczynam.\n" if ui_pl else "\nStarting.\n")

    for index, (key, label, how_long) in enumerate(steps, 1):
        print("-" * 66)
        print((f"KROK {index}/{len(steps)}: {label}") if ui_pl else (f"STEP {index}/{len(steps)}: {label}"))
        print("-" * 66)
        started = time.perf_counter()
        if key == "download":
            cmd_topic(args[0] if args and not args[0].startswith("-") else "awesome-list",
                      wide="--no-wide" not in args)
        elif key == "build":
            cmd_build()
        elif key == "backfill":
            cmd_backfill()
        elif key == "enrich":
            cmd_enrich(None)
        print((f"\n[✓] Krok {index} skończony w {time.perf_counter() - started:.0f}s\n") if ui_pl else (f"\n[✓] Step {index} finished in {time.perf_counter() - started:.0f}s\n"))

    print("=" * 66)
    print(" Gotowe. Baza jest zbudowana." if ui_pl else " Done. Database is built.")
    print("=" * 66)
    for line in status_mod.render(status_mod.collect(BASE_DIR / "data"))[1:8]:
        print(line)

    # Co zostało zrobione, a czego nie — bo „gotowe" bez tej informacji
    # wygląda wtedy jak skończona robota, a w bazie są tylko szacunki.
    from core import api

    if "--full" in args:
        print("\nMetadane narzędzi: pobrane (prawdziwe gwiazdki i języki)." if ui_pl else "\nTool metadata: fetched (real stars and languages).")
    else:
        if ui_pl:
            print("\nMetadane narzędzi: NIE pobrane. Ranking i tak działa — opiera się")
            print("na zgodzie kuratorów — ale gwiazdka przy narzędziu to na razie szacunek")
            print("z listy, nie liczba z repozytorium.")
        else:
            print("\nTool metadata: NOT fetched. Ranking still works — it uses curator consensus —")
            print("but a tool star count is currently an estimate from lists, not the repo's real count.")
        if not api.token():
            if ui_pl:
                print("\nPobranie ich wymaga zalogowania do GitHuba:")
                print("  gh auth login                  # albo: GITHUB_TOKEN=... ./awesome enrich")
            else:
                print("\nFetching it requires GitHub login:")
                print("  gh auth login                  # or: GITHUB_TOKEN=... ./awesome enrich")
        else:
            if ui_pl:
                print("\nJak je dociągnąć (30–60 min, Ctrl+C jest bezpieczny,")
                print("dokończenie jedzie od miejsca przerwania):")
                print("  ./awesome enrich && ./awesome build")
            else:
                print("\nHow to fetch it (30–60 min, Ctrl+C is safe, resumes where it stopped):")
                print("  ./awesome enrich && ./awesome build")
        print("Albo wszystko naraz od nowa: ./awesome start --full" if ui_pl else "Or do everything at once: ./awesome start --full")

    print("\nUruchamiam interfejs. Ctrl+C zamyka.\n" if ui_pl else "\nStarting the UI. Ctrl+C to exit.\n")
    return cmd_web(None)


def cmd_refresh(args):
    """Odświeżanie na żądanie, bez automatu w tle.

    Domyślnie (quick): lekki backfill tylko braków/nowych list
    (z retry_after) + build. Download jest pomijany, jeśli README są już
    lokalnie (wymuś: --download / --full). Bez enrich. Pełne odświeżenie:
    --full (albo jawne kroki), wtedy dochodzi backfill i enrich z limitem.
    """
    steps = [a for a in args if not a.startswith("-")]
    limit = _flag_int(args, "--enrich-limit", 1000)
    dry_run = "--dry-run" in args
    full = "--full" in args
    wanted = set(steps) & {"download", "backfill", "enrich", "build"}
    local_only = any(flag in args for flag in ("--local", "--offline", "--skip-download"))

    def enabled(name):
        if f"--skip-{name}" in args:
            return False
        if name in wanted:
            return True
        if wanted:
            return False
        if full:
            return True
        # domyślnie szybki tryb: download + backfill (lekki) + build
        if name == "enrich":
            return False
        return True

    plan = {
        "download": enabled("download"),
        "backfill": enabled("backfill"),
        "enrich": enabled("enrich"),
        "build": enabled("build"),
    }

    # README już są lokalnie? Nie pobieraj ponownie, chyba że user wyraźnie chce.
    readmes = 0
    pl = cli_is_pl()
    readme_dir = BASE_DIR / "offline-db" / "data" / "readmes"
    if readme_dir.exists():
        readmes = sum(1 for _ in readme_dir.glob("*.md"))
    if plan["download"] and not full and "download" not in wanted and "--download" not in args:
        if local_only or readmes > 0:
            plan["download"] = False
            if readmes > 0:
                msg = (f"[*] Mam {readmes} lokalnych README — pomijam download. (wymuś: --download)"
                       if pl else
                       f"[*] Found {readmes} local READMEs — skipping download. (force: --download)")
                print(msg)
            else:
                print("[*] Tryb lokalny — pomijam download." if pl else "[*] Local mode — skipping download.")

    print("[*] Odświeżanie bazy — na żądanie, bez automatu w tle."
          if pl else "[*] Refreshing database — on demand, nothing runs in background.")
    if not full and not wanted:
        if pl:
            print("    tryb szybki: lekki backfill (tylko braki, retry_after) + build; download pomijam, jeśli README są lokalnie.")
            print("    pełne odświeżenie: ./awesome refresh --full  (albo wymuś download: --download)")
        else:
            print("    quick mode: light backfill (missing/retry_after only) + build; download skipped if READMEs exist locally.")
            print("    full refresh: ./awesome refresh --full  (or force download: --download)")
    for name, on in plan.items():
        suffix = ""
        if name == "backfill" and on and not full and not ("backfill" in wanted):
            suffix = " (tylko braki)" if pl else " (missing only)"
        if name == "enrich" and on:
            suffix = f" (limit {limit})"
        state = ("tak" if on else "pomijam") if pl else ("yes" if on else "skip")
        print(f"    {name}: {state}{suffix}")
    if dry_run:
        print("\n(dry-run: nic nie uruchamiam)" if pl else "\n(dry-run: nothing executed)")
        return

    light_backfill = plan["backfill"] and (not full) and ("backfill" not in wanted)

    if plan["download"]:
        topic = steps[0] if steps and not steps[0].isdigit() else "awesome-list"
        print(f"\n=== {'pobieranie list' if pl else 'downloading lists'} (topic: {topic}) ===")
        cmd_topic(topic)
    if plan["backfill"]:
        print("\n=== metadane list ===" if pl else "\n=== list metadata ===")
        cmd_backfill(limit=None, force=False, only_missing=light_backfill)
    if plan["enrich"]:
        print(f"\n=== {'metadane narzędzi' if pl else 'tool metadata'} (limit {limit}) ===")
        cmd_enrich(limit)
    if plan["build"]:
        print("\n=== przebudowa bazy ===" if pl else "\n=== rebuilding database ===")
        cmd_build()
    print()
    cmd_status()


def cmd_enrich(limit=None):
    from core import enrich

    return 0 if enrich.enrich(limit=limit) is not None else 1


def cmd_backfill(limit=None, force=False, only_missing=False, loop=False, sleep_s=1):
    from core import backfill

    while True:
        try:
            backfill.clean_index()
            backfill.backfill(limit=limit, force=force, only_missing=only_missing)
        except KeyboardInterrupt:
            pl = cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break
        if not loop:
            break
        try:
            time.sleep(max(0, int(sleep_s)))
        except KeyboardInterrupt:
            pl = cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break


def cmd_validate_report(args=None):
    from core.validator import summarize_nongithub_log
    args = list(args or [])
    top = _int_arg(_flag(args, "--top"), 15, 1)
    report = summarize_nongithub_log(data_dir=BASE_DIR / "data", top=top)
    pl = cli_is_pl()
    if not report.get("ready"):
        print(("Brak logu: " + report.get("path", "")) if pl else ("No log: " + report.get("path", "")))
        print("Uruchom: ./awesome validate --non-github --limit 200" if pl else "Run: ./awesome validate --non-github --limit 200")
        return
    print(("\nPodsumowanie logu non-GitHub (same liczby):") if pl else ("\nNon-GitHub log summary (numbers only):"))
    print(f"  plik: {report['path']}")
    print(f"  sprawdzeń w logu: {report['total']}")
    print(f"  OK: {report['alive']}  dead: {report['dead']}  niepewne: {report['unknown']}")
    def show(title, items):
        if not items:
            return
        print(f"\n{title}")
        for it in items:
            print(f"  {it['count']:>6}  {it['name']}")
    show("Top powody:" if pl else "Top reasons:", report.get("reasons", []))
    show("Top domeny:" if pl else "Top domains:", report.get("hosts", []))
    show("Top domeny dead:" if pl else "Top dead domains:", report.get("dead_hosts", []))
    show("Top domeny niepewne:" if pl else "Top unknown domains:", report.get("unknown_hosts", []))


def cmd_validate_retry(limit=None):
    from core.validator import Validator
    v = Validator()
    checked = v.retry_deferred(limit=limit, verbose=True)
    pl = cli_is_pl()
    print((f"\nPonowiono: {checked}") if pl else (f"\nRetried: {checked}"))


def cmd_validate(limit=None, non_github=False, loop=False, sleep_s=1):
    from core.validator import Validator

    while True:
        try:
            report = Validator().validate_all(limit=limit, non_github=non_github)
        except KeyboardInterrupt:
            pl = cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break
        pl = cli_is_pl()
        mode = ("metadane narzędzi GitHub + linki spoza GitHuba" if non_github else "metadane narzędzi GitHub") if pl else ("GitHub tool metadata + non-GitHub links" if non_github else "GitHub tool metadata")
        print(f"\n{'Tryb' if pl else 'Mode'}: {mode}")
        print((f"Sprawdzono w tym przebiegu: {report['total_checked']}") if pl else (f"Checked in this run: {report['total_checked']}"))
        print((f"  znalezionych metadanych GitHub: {report['github_found']}") if pl else (f"  GitHub metadata found: {report['github_found']}"))
        if non_github:
            print((f"  sprawdzonych linków spoza GitHuba: {report['non_github_checked']}") if pl else (f"  non-GitHub links checked: {report['non_github_checked']}"))
        print((f"Stan całej bazy ({report['total']:,} narzędzi):") if pl else (f"Whole DB status ({report['total']:,} tools):"))
        print((f"  żywych {report['alive']:,} · martwych {report['dead']:,} · jeszcze nie sprawdzonych {report['unknown']:,}") if pl else
              (f"  alive {report['alive']:,} · dead {report['dead']:,} · not checked yet {report['unknown']:,}"))
        if not non_github and report.get("unknown", 0):
            print("  Uwaga: ten tryb nie sprawdza linków spoza GitHuba." if pl else "  Note: this mode does not check non-GitHub links.")
            print("  Dla backlogu spoza GitHuba: ./awesome validate --non-github --limit 200 --loop --sleep 1" if pl else "  For non-GitHub backlog: ./awesome validate --non-github --limit 200 --loop --sleep 1")
        print((f"  czas: {report['seconds']}s") if pl else (f"  time: {report['seconds']}s"))
        if not loop:
            break
        if report.get("total_checked", 0) == 0:
            pl = cli_is_pl()
            print("Brak nowych do sprawdzenia. Kończę pętlę." if pl else "Nothing new to check. Stopping loop.")
            break
        try:
            time.sleep(max(0, int(sleep_s)))
        except KeyboardInterrupt:
            pl = cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break


def cmd_catalog_audit(args):
    """Lista i linki, które wyglądają jak zatrucie katalogu.

    To NIE jest skaner złośliwego oprogramowania. Robimy jedno uczciwie:
    z danych, które już mamy lokalnie, wypisujemy listy, które nie wyglądają
    na katalog narzędzi (0 gwiazdek przy setkach linków, jedna domena zamiast
    katalogu, martwe linki, klon), oraz linki podszywające się pod zaufane
    domeny. Każdy wiersz da się sprawdzić ręcznie.
    """
    from core import poisoning, store

    limit = _limit_from(args, 20)
    out = _flag(args, "--out")
    conn = store.connect(BASE_DIR / "data", read_only=True)
    min_tools = _flag_int(args, "--min-tools", 20)
    min_tools = 20 if min_tools is None else max(1, min_tools)

    pl = cli_is_pl()
    lang = "pl" if pl else "en"
    lists = poisoning.scan_lists(conn, min_tools=min_tools, limit=limit)
    print((f"\nListy z >= {min_tools} narzędziami, które warto obejrzeć (sprawdziłem {len(lists)}):\n") if pl else
          (f"\nLists with >= {min_tools} tools worth reviewing (checked {len(lists)}):\n"))
    if not lists:
        print("  Nic nie wygląda na rozrzucanie linków." if pl else "  Nothing looks like link dumping.")
    for item in lists:
        print(f"  {item['full_name']}  ({item['tools']} {'narzędzi' if pl else 'tools'}, ★{item['stars']})")
        for warning in item["attention"]:
            print(f"      ⚠ {warning}")
        for note in item["info"]:
            print(f"      · {note}")

    risky = poisoning.scan_tools(conn, limit=10)
    print((f"\nLinki wyglądające jak podszywanie domen ({len(risky)}):\n") if pl else (f"\nLinks that look like domain spoofing ({len(risky)}):\n"))
    if not risky:
        print("  Brak." if pl else "  None.")
    for item in risky:
        print(f"  {item['url']}")
        print(f"      {', '.join(item['flags'])} — {'z listy' if pl else 'from list'} {item['source_repo']}")

    print("\nTo są wskazówki do ręcznego sprawdzenia, nie werdykt bezpieczeństwa." if pl else "\nThese are hints for manual review, not a security verdict.")
    print("Żaden skaner nie gwarantuje, że czegoś nie przepuści." if pl else "No scanner guarantees it won't miss something.")

    report = {
        "category": "catalog-audit",
        "min_tools": min_tools,
        "suspicious_lists": lists,
        "risky_links": risky,
    }
    save_path = Path(out) if out else (BASE_DIR / "data" / "audit_report.json")
    save_path.parent.mkdir(parents=True, exist_ok=True)
    if save_path.suffix.lower() == ".jsonl":
        with save_path.open("w", encoding="utf-8") as fh:
            for item in lists:
                fh.write(json.dumps({"category": "suspicious-list", **item}, ensure_ascii=False) + "\n")
            for item in risky:
                fh.write(json.dumps({"category": "risky-link", **item}, ensure_ascii=False) + "\n")
    else:
        save_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{'Zapisano raport' if lang=='pl' else 'Saved report'}: {save_path}")
    conn.close()


def cmd_test(args=None):
    """Run smoke tests, bootstrapping deps if needed."""
    from core import bootstrap

    args = args or []
    py = sys.executable
    if not bootstrap.has_flask(py):
        venv_py = bootstrap.venv_python()
        if venv_py.exists() and bootstrap.has_flask(venv_py):
            py = str(venv_py)
        else:
            print("[*] Flask not found in current Python; trying bootstrap...")
            ensured = bootstrap.ensure_flask_interpreter(verbose=True)
            if ensured:
                py = str(ensured)
            else:
                print("[!] Could not bootstrap Flask. Tests may fail in env-dependent cases.")
                print("    Try: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt")
    cmd = [py, str(BASE_DIR / "tests" / "smoke_test.py"), *args]
    print(f"[*] Running: {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=str(BASE_DIR), check=False).returncode


def cmd_selfcheck(tools_db):
    """Czy katalog znajduje znane narzędzie po nazwie. Prawda z zewnątrz.

    To nie jest test jednostkowy: lista 15 narzędzi i ich właścicieli
    pochodzi ze świata, nie z moich założeń o własnym kodzie. Dlatego wynik
    tu jest zewnętrzny dla kodu, który ocenia.
    """
    from core import selfcheck

    first, in_top, misses = selfcheck.run(tools_db)
    total = len(selfcheck.KNOWN_TOOLS)
    pl = cli_is_pl()
    print((f"\nSprawdzam {total} znanych narzędzi (nazwa → repozytorium):") if pl else (f"\nChecking {total} known tools (name → repository):"))
    print((f"  właściwe repo na pozycji #1: {first}/{total}") if pl else (f"  correct repo at #1: {first}/{total}"))
    print((f"  właściwe repo w top 3:        {in_top}/{total}") if pl else (f"  correct repo in top 3: {in_top}/{total}"))
    if misses:
        print("\n  Nie na #1:" if pl else "\n  Not at #1:")
        for miss in misses:
            where = ("jest w top 3" if miss["in_top"] else "poza top 3") if pl else ("in top 3" if miss["in_top"] else "outside top 3")
            print(f"    {miss['query']:12} → {miss['got'][:44]:44} ({where})")
        if pl:
            print("\n  Przyczyna jest znana i nie jest przypadkowa: ranking czyta to, co")
            print("  autor napisał — nazwę, opis, gwiazdki, tematy. Repozytorium")
            print("  fanowskie, które powtarza nazwę narzędzia w opisie, potrafi")
            print("  wyprzedzić oryginał. Kodu program nie czyta.")
        else:
            print("\n  The cause is known and not random: ranking reads what the author wrote —")
            print("  name, description, stars, topics. A fan repo repeating the tool name")
            print("  in its description can outrank the original. The code is not read.")
    return 0


def cmd_untrusted(args=None):
    """Skan bazy pod kątem tekstu wyglądającego na instrukcje (prompt injection).

    Opisy w bazie napisali obcy ludzie. Dziś nie ma tam ani jednego
    "ignoruj poprzednie instrukcje", ale warto to sprawdzać samemu, zamiast
    ufać obietnicy. Ten sam filtr siedzi w serwerze MCP.
    """
    args = list(args or [])
    from core import store, untrusted

    data_dir = BASE_DIR / "data"
    if "--mark-reviewed" in args:
        url = _flag(args, "--url")
        field = _flag(args, "--field") or "description"
        rule_id = _flag(args, "--rule")
        reason = _flag(args, "--reason") or "reviewed manually"
        digest = _flag(args, "--hash")
        if not (url and rule_id):
            ui_pl = cli_is_pl()
            print("Użycie: awesome untrusted --mark-reviewed --url <url_norm> --rule <rule_id> [--field name|description] [--hash <content_hash>] [--reason \"...\"]" if ui_pl else "Usage: awesome untrusted --mark-reviewed --url <url_norm> --rule <rule_id> [--field name|description] [--hash <content_hash>] [--reason \"...\"]")
            return
        if not digest:
            conn = store.connect(read_only=True)
            _tools, hits = untrusted.scan(conn, data_dir=data_dir)
            conn.close()
            match = next((h for h in hits if h["url"] == url and h["field"] == field and rule_id in h["rule_ids"]), None)
            if not match:
                ui_pl = cli_is_pl()
                print("Nie znaleziono pasującego trafienia (sprawdź --url/--field/--rule)." if ui_pl else "No matching finding (check --url/--field/--rule).")
                return
            digest = match["content_hash"]
        entry = untrusted.add_override(url, field, rule_id, digest, reason, data_dir=data_dir)
        print(f"{'Zapisano wyjątek' if cli_lang(sys.argv[1:])=='pl' else 'Saved override'}: {entry['url_norm']} {entry['field']} {entry['rule_id']} {entry['content_hash']}")
        return

    conn = store.connect(read_only=True)
    tools, hits = untrusted.scan(conn, data_dir=data_dir)
    conn.close()
    open_hits = [h for h in hits if h.get("status") != "reviewed_false_positive"]
    reviewed_hits = [h for h in hits if h.get("status") == "reviewed_false_positive"]
    pl = cli_is_pl()
    print((f"\nSkan {tools:,} narzędzi pod kątem prompt injection") if pl else (f"\nScanned {tools:,} tools for prompt injection"))
    if not hits:
        print("  Czysto: nic nie wygląda na polecenia dla modelu." if pl else "  Clean: nothing looks like instructions for the model.")
    else:
        print((f"  Podejrzane: {len(open_hits)} otwarte, {len(reviewed_hits)} oznaczone jako false positive") if pl else (f"  Suspicious: {len(open_hits)} open, {len(reviewed_hits)} marked as false positive"))
        for hit in open_hits[:25]:
            print(f"  - {hit['name'][:38]:38} {hit['field']:11} {', '.join(hit['findings'])}")
            print(f"      {hit['url']}")
            print(f"      hash: {hit['content_hash']}  rules: {', '.join(hit['rule_ids'])}")

    out = _flag(args, "--out")
    path = Path(out) if out else (BASE_DIR / "data" / "untrusted.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"category": "prompt-injection", **hit} for hit in hits]
    if path.suffix.lower() == ".jsonl":
        with path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        path.write_text(json.dumps({"scanned": tools, "open": len(open_hits), "reviewed": len(reviewed_hits), "hits": rows}, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    pl = cli_is_pl()
    print(f"  {'Zapisano raport' if pl else 'Saved report'}: {path}")


def cmd_leaks(args=None):
    """Lokalny skan pod kątem możliwych wycieków sekretów (tokeny, klucze API).

    Heurystyki: mogą być fałszywe alarmy i mogą czegoś nie wykryć. Wyniki
    wymagają ręcznej weryfikacji. Nic nie jest zgłaszane ani wysyłane —
    raport służy tylko do lokalnego sprawdzenia.
    """
    args = list(args or [])
    from core import leaks, store
    out = _flag(args, "--out")

    scan_readmes_flag = False
    readmes_path = None
    scan_repo_flag = False
    repo_path = None
    scan_db = True
    extra_patterns = []

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--readmes":
            scan_readmes_flag = True
            if i + 1 < len(args) and not str(args[i + 1]).startswith("-"):
                readmes_path = args[i + 1]
                i += 1
        elif arg == "--repo":
            scan_repo_flag = True
            if i + 1 < len(args) and not str(args[i + 1]).startswith("-"):
                repo_path = args[i + 1]
                i += 1
        elif arg == "--pattern" and i + 1 < len(args):
            extra_patterns.append((args[i + 1], "Custom pattern"))
            i += 1
        elif arg in ("--no-db", "--only-repo", "--skip-db"):
            scan_db = False
        i += 1

    if scan_readmes_flag and not readmes_path:
        for candidate in (BASE_DIR / "offline-db" / "data" / "readmes",
                          BASE_DIR / "data" / "readmes"):
            if candidate.is_dir():
                readmes_path = str(candidate)
                break
        if readmes_path is None:
            readmes_path = str(BASE_DIR / "offline-db" / "data" / "readmes")
    if scan_repo_flag and not repo_path:
        repo_path = str(BASE_DIR)

    pl = cli_is_pl()
    hits = []
    if scan_db:
        conn = store.connect(read_only=True)
        tools, hits = leaks.scan(conn, extra=extra_patterns)
        conn.close()
        print((f"\nSkan bazy: {tools:,} narzędzi pod kątem możliwych wycieków sekretów") if pl else (f"\nDB scan: {tools:,} tools checked for possible secret leaks"))
    else:
        print("\nSkan wycieków (bez bazy narzędzi)" if pl else "\nLeak scan (without tool DB)")

    if scan_readmes_flag:
        files, r_hits = leaks.scan_readmes(readmes_path, extra=extra_patterns)
        print((f"Skan README: {files} plików ({readmes_path})") if pl else (f"README scan: {files} files ({readmes_path})"))
        hits = list(hits) + list(r_hits)

    if scan_repo_flag:
        files, r_hits = leaks.scan_repo(repo_path, extra=extra_patterns)
        print((f"Skan repo: {files} plików śledzonych ({repo_path})") if pl else (f"Repo scan: {files} tracked files ({repo_path})"))
        hits = list(hits) + list(r_hits)

    if not hits:
        print("  Czysto: nie znaleziono znanych formatów tokenów/kluczy." if pl else "  Clean: no known token/key formats found.")
        print("  (to heurystyki — brak trafień nie gwarantuje braku wycieków)" if pl else "  (heuristics only — no hits does not guarantee no leaks)")
    else:
        print((f"  Podejrzane trafienia: {len(hits)} (wymaga ręcznej weryfikacji)") if pl else (f"  Suspicious hits: {len(hits)} (manual review required)"))
        print("  Sekrety w raporcie są maskowane; nic nie jest wysyłane automatycznie." if pl else "  Secrets are masked in the report; nothing is sent automatically.")
        for hit in hits[:40]:
            where = hit["source"] or hit["url"] or "-"
            print(f"  - {hit['name'][:34]:34} [{hit['kind']}] {hit['field']}")
            print(f"      {where}  {'próbka' if pl else 'sample'}: {hit['sample']}")
        if len(hits) > 40:
            print((f"  ... i {len(hits) - 40} kolejnych") if pl else (f"  ... and {len(hits) - 40} more"))

    path = Path(out) if out else (BASE_DIR / "data" / "leaks_report.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"category": "leak", **hit} for hit in hits]
    if path.suffix.lower() == ".jsonl":
        with path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        path.write_text(json.dumps({"hits": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    pl = cli_is_pl()
    print(f"  {'Zapisano raport' if pl else 'Saved report'}: {path}")

    # statystyki liczbowe (bez nazw/tokenów/adresów/surowych danych)
    by_kind = {}
    for hit in hits:
        k = hit.get("kind", "unknown")
        by_kind[k] = by_kind.get(k, 0) + 1
    score = max(0, 100 - 15 * len(by_kind) - min(40, len(hits)))
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    stats_path = BASE_DIR / "data" / "leaks_stats.jsonl"
    stat = {
        "ts": ts,
        "total_hits": len(hits),
        "kinds": len(by_kind),
        "by_kind": by_kind,
        "score_0_100": score,
    }
    with stats_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(stat, ensure_ascii=False) + "\n")
    print(f"  {'Zapisano statystyki (same liczby)' if pl else 'Saved stats (numbers only)'}: {stats_path}")
    print(f"  {'Wskaźnik higieny' if pl else 'Hygiene score'}: {score}/100")

    # draft do ręcznego zgłoszenia (bez sekretów/adresów/tokenów) — nie wysyłamy automatycznie
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    draft_path = BASE_DIR / "data" / f"leak_owner_draft_{stamp}.md"
    draft = (
        "# Draft zgłoszenia (do ręcznego wysłania)\n\n"
        "To jest szablon. Nie wysyłaj automatycznie. Uzupełnij miejsca w nawiasach.\n"
        "Nie wklejaj wartości sekretu/tokena.\n\n"
        "## Co\n"
        "- Wykryto możliwy wyciek sekretu (heurystyka, wymaga ręcznej weryfikacji).\n"
        f"- Liczba trafień (lokalnie): {len(hits)}\n"
        f"- Liczba kategorii: {len(by_kind)}\n"
        f"- Wskaźnik higieny: {score}/100\n"
        f"- Czas skanu (UTC): {ts}\n\n"
        "## Gdzie\n"
        "- [repo/właściciel]\n"
        "- [plik/ścieżka lub zakres]\n"
        "- [data wykrycia]\n\n"
        "## Dlaczego to ważne\n"
        "- Sekret w publicznym miejscu może zostać przejęty przez osoby trzecie.\n\n"
        "## Proponowana naprawa\n"
        "1. Unieważnić/rotować sekret.\n"
        "2. Usunąć sekret z historii/pliku (jeśli potwierdzony).\n"
        "3. Zastąpić sekret zmienną środowiskową / managerem sekretów.\n"
        "4. Potwierdzić naprawę.\n\n"
        "## Uwaga\n"
        "- Ten draft nie zawiera sekretów, tokenów ani surowych adresów.\n"
    )
    draft_path.write_text(draft, encoding="utf-8")
    print(f"  {'Zapisano draft zgłoszenia (bez auto-wysyłki)' if pl else 'Saved report draft (no auto-send)'}: {draft_path}")


def cmd_export(fmt, out=None, limit=None, redact=False):
    from core import store

    conn = store.connect()
    path = Path(out) if out else BASE_DIR / "data" / f"tools.{fmt}"
    if fmt == "csv":
        count = store.export_csv(conn, path, limit, redact=redact)
    else:
        count = store.export_json(conn, path, limit, redact=redact)
    ui_pl = cli_is_pl()
    msg = (f"Zapisano {count} pozycji do {path}") if ui_pl else (f"Saved {count} items to {path}")
    if redact:
        msg += " (redacted)" if not ui_pl else " (z redakcją sekretów)"
    print(msg)


def cmd_check(curator):
    ui_pl = cli_is_pl()
    installed = curator.list_installed()
    if not installed:
        print("Brak zainstalowanych narzędzi." if ui_pl else "No installed tools.")
        return
    for name, info in installed.items():
        path = Path(info["path"])
        if not path.exists():
            print(f"  {name}: {'NIE ISTNIEJE' if cli_is_pl() else 'MISSING'}")
            continue
        if info["method"] == "git":
            result = subprocess.run(
                ["git", "-C", str(path), "log", "-1", "--format=%h %ai"],
                capture_output=True, text=True,
            )
            print(f"  {name}: {result.stdout.strip() or ('brak commitów' if cli_is_pl() else 'no commits')}")
        else:
            print(f"  {name}: {info['method']} (bez weryfikacji)")


def require_database(base_dir, quiet=False):
    """Pusta albo nieistniejąca baza to nie "brak wyników".

    Bez tego ktoś, kto sklonował repo i odpalił szukaj, widzi "Znaleziono: 0"
    i myśli, że program nie działa. Mówimy wprost, co odpalić, i kończymy
    kodem 1 — nie wypisujemy pustej tabeli.
    """
    db_file = Path(base_dir) / "data" / "awesome.db"
    if not db_file.exists():
        if not quiet:
            pl = cli_is_pl()
            print("\nNie ma jeszcze bazy. Zbuduj ją jednym poleceniem:" if pl else "\nNo database yet. Build it with one command:")
            print("  ./awesome start")
            print("\n(Pobiera awesome listy z GitHuba i buduje indeks. 10–25 min.)" if pl else "\n(Downloads awesome lists from GitHub and builds the index. 10–25 min.)")
        raise SystemExit(1)
    from core import store

    try:
        with store.connect(Path(base_dir) / "data", read_only=True) as probe:
            count = probe.execute("SELECT COUNT(*) FROM tools").fetchone()[0]
    except Exception:
        count = 0
    if count == 0:
        if not quiet:
            pl = cli_is_pl()
            print("\nBaza jest pusta — build nic z niej nie wyciągnął." if pl else "\nDatabase is empty — build produced no data.")
            print("  ./awesome build      # przebuduj z pobranych README" if pl else "  ./awesome build      # rebuild from downloaded READMEs")
            print("  ./awesome status     # co dokładnie brakuje" if pl else "  ./awesome status     # what's missing")
        raise SystemExit(1)


def store_connect_readonly():
    from core import store

    return store.connect(BASE_DIR / "data", read_only=True)




def parse_search_args(args):
    filters = {"limit": 20, "sort": "score", "min_stars": 0,
               "min_consensus": 0, "lang": None, "platform": None,
               "domain": None, "source": None, "alive_only": False}
    query_parts = []
    i = 0
    valued = {"--limit", "--lang", "--os", "--platform", "--domain", "--list",
              "--min-stars", "--min-consensus", "--sort"}
    while i < len(args):
        arg = args[i]
        if arg == "--alive":
            filters["alive_only"] = True
        elif arg in valued and i + 1 < len(args):
            key, value = arg, args[i + 1]
            if key == "--limit":
                filters["limit"] = _int_arg(value, 20, 1)
            elif key == "--lang":
                filters["lang"] = value
            elif key in {"--os", "--platform"}:
                filters["platform"] = value
            elif key == "--domain":
                filters["domain"] = value
            elif key == "--list":
                filters["source"] = value
            elif key == "--min-stars":
                filters["min_stars"] = _int_arg(value, 0)
            elif key == "--min-consensus":
                filters["min_consensus"] = _int_arg(value, 0)
            elif key == "--sort":
                filters["sort"] = value
            i += 1
        else:
            query_parts.append(arg)
        i += 1
    return " ".join(query_parts).strip(), filters


def main():
    if len(sys.argv) < 2:
        print(help_text(sys.argv[1:]))
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]
    lang = cli_lang(sys.argv[1:])

    if cmd == "--help" or cmd == "-h" or cmd == "help":
        print(help_text(sys.argv[1:]))
        return

    def dbs():
        require_database(BASE_DIR)
        return ToolsDB(), AwesomeDB(), ToolCurator()

    if cmd == "search" and args:
        query, filters = parse_search_args(args)
        if not query:
            print("Usage: awesome search <query> [--lang python --os windows]" if lang != "pl" else "Użycie: awesome search <zapytanie> [--lang python --os windows]")
            return
        tools_db, _, _ = dbs()
        min_consensus = filters.pop("min_consensus", 0)
        limit = filters.pop("limit")
        if min_consensus:
            results = tools_db.search(query, limit=min(limit * 5, 500), **filters)
            results = [t for t in results if t["lists_count"] >= min_consensus][:limit]
        else:
            results = tools_db.search(query, limit=limit, **filters)
        filters["limit"] = limit
        # Cztery narzędzia o nazwie "Sherlock" to cztery różne projekty —
        # bez właściciela laik widzi same duplikaty.
        tools_db.disambiguate(results)
        pl = lang == "pl"
        print(f"\n{'Szukaj' if pl else 'Search'}: {query}")
        shown = {k: v for k, v in filters.items() if v not in (None, 0, False, "")}
        if shown:
            label = "Filtry" if pl else "Filters"
            print(f"{label}: " + " ".join(f"{k}={v}" for k, v in shown.items()))
        label = "Znaleziono" if pl else "Found"
        print(f"{label}: {len(results)}\n")
        hints = tools_db.narrowing_hints(query, filters, len(results))
        if hints:
            if pl:
                print(f"Uwaga: {len(hints)} filtry łączy AND i zostawiły {len(results)} wynik(ów).")
                for k, v, c in hints:
                    print(f"    bez {k}={v}  →  {c} wyników")
            else:
                print(f"Note: {len(hints)} filters are combined with AND and left {len(results)} result(s).")
                for k, v, c in hints:
                    print(f"    without {k}={v}  →  {c} results")
            print()
        print_tools(results, filters["limit"])
    elif cmd in {"langs", "platforms", "domains"}:
        tools_db, _, _ = dbs()
        {"langs": cmd_langs, "platforms": cmd_platforms, "domains": cmd_domains}[cmd](tools_db)
    elif cmd == "lists":
        tools_db, _, _ = dbs()
        cmd_lists(tools_db, n=_limit_from(args, 20))
    elif cmd == "list" and args:
        tools_db, _, _ = dbs()
        cmd_list(tools_db, args[0])
    elif cmd in {"diff", "diff-lists", "diff_lists"} and len(args) >= 2:
        tools_db, _, _ = dbs()
        cmd_diff_lists(tools_db, args[0], args[1])
    elif cmd in {"diff", "diff-lists", "diff_lists"}:
        ui_pl = cli_is_pl()
        print("Użycie: awesome diff <owner/repo-a> <owner/repo-b>" if ui_pl else "Usage: awesome diff <owner/repo-a> <owner/repo-b>")
    elif cmd in {"mentions", "why"} and args:
        tools_db, _, _ = dbs()
        (cmd_mentions if cmd == "mentions" else cmd_why)(tools_db, args[0])
    elif cmd in {"evidence", "provenance"} and args:
        tools_db, _, _ = dbs()
        cmd_evidence(tools_db, args[0])
    elif cmd == "underrated":
        tools_db, _, _ = dbs()
        lang = _flag(args, "--lang")
        platform = _flag(args, "--os")
        limit = _int_arg(_flag(args, "--limit"), 20, 1)
        cmd_underrated(tools_db, limit=limit, lang=lang, platform=platform)
    elif cmd in {"gems", "hidden_gem", "hidden-gem", "perelki", "perełki"}:
        tools_db, _, _ = dbs()
        cmd_gems(tools_db, limit=_limit_from(args, 20), lang=_flag(args, "--lang"))
    elif cmd in {"consensus", "top", "zgoda"}:
        tools_db, _, _ = dbs()
        print("\nNajwiększa zgoda kuratorów (niezależne listy):" if cli_is_pl() else "\nHighest curator consensus (independent lists):")
        print_tools(tools_db.top_consensus(limit=_limit_from(args, 20)),
                    _limit_from(args, 20), show_url=False)
    elif cmd == "info" and args:
        tools_db, repo_db, curator = dbs()
        cmd_info(tools_db, repo_db, curator, args[0])
    elif cmd == "demo":
        tools_db, repo_db, _ = dbs()
        cmd_demo(repo_db, tools_db)
    elif cmd == "repos" and args:
        _, repo_db, _ = dbs()
        cmd_repos(repo_db, " ".join(args))
    elif cmd == "random":
        tools_db, _, _ = dbs()
        cmd_random(tools_db)
    elif cmd == "audit":
        # Bez argumentu: czy katalog nie jest zatruty fałszywymi listami.
        # Z argumentem (jak dawniej): audyt jednego repozytorium.
        if args and not args[0].startswith("-"):
            _, repo_db, _ = dbs()
            cmd_audit(repo_db, args[0], online="--online" in args)
        else:
            cmd_catalog_audit(args)
    elif cmd == "watch":
        cmd_watch(args)
    elif cmd == "stats":
        tools_db, repo_db, curator = dbs()
        cmd_stats(repo_db, tools_db, curator)
    elif cmd == "top":
        _, repo_db, _ = dbs()
        cmd_top(repo_db, _int_arg(args[0], 10, 1) if args else 10)
    elif cmd == "install" and args:
        _, _, curator = dbs()
        cmd_install(curator, args[0])
    elif cmd == "uninstall" and args:
        _, _, curator = dbs()
        cmd_uninstall(curator, args[0])
    elif cmd == "installed":
        _, _, curator = dbs()
        cmd_installed(curator)
    elif cmd == "collections":
        _, _, curator = dbs()
        cmd_collections(curator)
    elif cmd == "collection" and args:
        _, _, curator = dbs()
        cmd_collection(curator, args[0])
    elif cmd == "create" and len(args) >= 2:
        _, _, curator = dbs()
        curator.create_collection(args[0], " ".join(args[1:]), [])
        pl = cli_is_pl()
        print((f"Utworzono kolekcję: {args[0]}") if pl else (f"Created collection: {args[0]}"))
    elif cmd == "add" and len(args) >= 3:
        _, _, curator = dbs()
        pl = cli_is_pl()
        print(("Dodano." if curator.add_to_collection(args[0], args[1]) else "Brak kolekcji.") if pl else ("Added." if curator.add_to_collection(args[0], args[1]) else "Collection not found."))
    elif cmd in {"start", "start-here", "pierwszy-raz"}:
        sys.exit(cmd_start(args) or 0)
    elif cmd in {"shortlist", "moja-lista"}:
        tools_db, _, _ = dbs()
        cmd_shortlist(tools_db, args)
    elif cmd in {"mcp", "agent"}:
        sys.exit(cmd_mcp(args) or 0)
    elif cmd in {"clones", "kopie"}:
        tools_db, _, _ = dbs()
        cmd_clones(tools_db, args)
    elif cmd in {"status", "stan"}:
        cmd_status(args)
    elif cmd in {"refresh", "odswiez"}:
        from core import store
        with store.write_lock(BASE_DIR / "data"):
            cmd_refresh(args)
    elif cmd in {"build", "rebuild"}:
        from core import store
        with store.write_lock(BASE_DIR / "data"):
            sys.exit(cmd_build())
    elif cmd == "enrich":
        from core import store
        with store.write_lock(BASE_DIR / "data"):
            cmd_enrich(_flag_int(args, "--limit"))
    elif cmd == "backfill":
        from core import store
        with store.write_lock(BASE_DIR / "data"):
            cmd_backfill(_flag_int(args, "--limit"), force="--force" in args,
                         only_missing="--only-missing" in args,
                         loop="--loop" in args,
                         sleep_s=_int_arg(_flag(args, "--sleep"), 1, 0))
    elif cmd == "test":
        sys.exit(cmd_test(args) or 0)
    elif cmd in {"selfcheck", "sprawdz-siebie"}:
        tools_db, _, _ = dbs()
        cmd_selfcheck(tools_db)
    elif cmd in {"untrusted", "trust"}:
        cmd_untrusted(args)
    elif cmd in {"leaks", "secrets", "wycieki"}:
        cmd_leaks(args)
    elif cmd == "validate":
        if "--report" in args:
            cmd_validate_report(args)
        else:
            from core import store
            with store.write_lock(BASE_DIR / "data"):
                if "--retry" in args:
                    cmd_validate_retry(_flag_int(args, "--limit", None))
                else:
                    cmd_validate(
                        _flag_int(args, "--limit", None),
                        non_github="--non-github" in args,
                        loop="--loop" in args,
                        sleep_s=_int_arg(_flag(args, "--sleep"), 1, 0),
                    )
    elif cmd in {"doctor", "diagnostyka", "co-jest-nie-tak"}:
        sys.exit(cmd_doctor() or 0)
    elif cmd in {"download", "pobierz"}:
        if args:
            cmd_topic(args[0], wide="--narrow" not in args,
                      limit=_limit_from(args, None))
        else:
            # no arg: download missing READMEs (same as status suggests)
            from core import store
            with store.write_lock(BASE_DIR / "data"):
                cmd_refresh(["download", "--skip-backfill", "--skip-enrich", "--skip-build"])
    elif cmd == "export" and args:
        # Nie: cmd_export(args[0], args[1] ...) — brało "--out" jako ścieżkę
        # i pisało plik o nazwie "--out" (171 MB) zamiast podanego miejsca.
        fmt = args[0]
        rest = args[1:]
        if rest and rest[0] in {"json", "csv"}:
            fmt, rest = rest[0], rest[1:]
        cmd_export(fmt, out=_flag(rest, "--out"), limit=_flag_int(rest, "--limit", None), redact="--redact" in rest)
    elif cmd == "check":
        _, _, curator = dbs()
        cmd_check(curator)
    elif cmd == "tui":
        cmd_tui()
    elif cmd == "web":
        port = None
        for a in args:
            try:
                port = int(a)
                break
            except (TypeError, ValueError):
                pass
        cmd_web(port, background="--background" in args or "--detach" in args)
    elif cmd == "fetch" and args:
        cmd_fetch(args[0])
    elif cmd == "topic" and args:
        cmd_topic(args[0])
    else:
        # Bez tego "./awesome serch nmap" wypisywał po cichu całą pomoc i
        # wychodził z kodem 0, więc literówka była niewykrywalna — ani dla
        # człowieka, ani dla skryptu. Podpowiedzi biorę z helpa, więc lista
        # komend ma jedno źródło prawdy.
        known = sorted(set(re.findall(r"awesome ([a-z_-]+)", __doc__ or "")))
        if cmd in known:
            # Komenda jest, ale bez argumentu. Dawniej to wyglądało jak
            # "nieznana komenda", bo gałąź dispatchera wymagała argumentów.
            if lang == "pl":
                pl = cli_is_pl()
                print((f"`awesome {cmd}` potrzebuje argumentu — np. nazwy narzędzia albo zapytania.") if pl else (f"`awesome {cmd}` needs an argument — e.g. a tool name or query."))
                print("Wszystkie komendy: ./awesome help --lang pl")
            else:
                print(f"`awesome {cmd}` requires an argument — e.g. a tool name or query.")
                print("All commands: ./awesome help")
            return 2
        if lang == "pl":
            print(f"Nieznana komenda: {cmd}")
        else:
            print(f"Unknown command: {cmd}")
        close = difflib.get_close_matches(cmd, known, n=3)
        if close:
            label = "Czy chodziło o" if lang == "pl" else "Did you mean"
            print(f"{label}: " + ", ".join(close))
        if lang == "pl":
            print("Wszystkie komendy: ./awesome help --lang pl")
        else:
            print("All commands: ./awesome help")
        return 2


if __name__ == "__main__":
    # sys.exit, nie samo main(): bez tego "Nieznana komenda" zwracało kod 0
    # i skrypt nie mógł odróżnić literówki od sukcesu.
    sys.exit(main() or 0)
