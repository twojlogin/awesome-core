#!/usr/bin/env python3
"""What is in the DB, what is stale, what is missing — and what to do next.

This module uses only local files (SQLite + index.json + README dir). It does
not touch the network, so it works offline.
"""

import calendar
import json
import time
from pathlib import Path

from core import store
from core.enrich import missing_repos

BASE_DIR = Path(__file__).parent.parent


def collect(data_dir=None, lang="pl"):
    """Zwraca stan bazy + co warto odświeżyć. Nic nie uruchamia."""
    pl = str(lang).lower().startswith("pl")
    path = store.db_path(data_dir)
    if not store.db_ready(data_dir):
        return {
            "ready": False,
            "db": str(path),
            "steps": [
                {"id": "download", "label": "Pobierz listy" if pl else "Download lists", "command": "./awesome download"},
                {"id": "build", "label": "Zbuduj bazę" if pl else "Build database", "command": "./awesome build"},
            ],
        }

    conn = store.connect(data_dir, read_only=True)
    row = conn.execute(
        "SELECT COUNT(*) tools, COUNT(DISTINCT source_repo) lists, "
        "COALESCE(SUM(tool_stars=0), 0) tools_no_meta, "
        "COALESCE(SUM(tool_stars=0 AND url_norm LIKE 'github.com/%'), 0) "
        "github_no_meta, COALESCE(SUM(alive=1), 0) alive, "
        "COALESCE(SUM(alive=0), 0) dead, "
        "COALESCE(SUM(alive IS NULL), 0) unknown, "
        "COALESCE(SUM(alive IS NULL AND alive_reason = '' AND url_norm NOT LIKE 'github.com/%'), 0) unknown_nongithub "
        "FROM tools"
    ).fetchone()
    mentions = conn.execute("SELECT COUNT(*) FROM tool_mentions").fetchone()[0]
    repo_stats = conn.execute(
        "SELECT COUNT(*) lists_total, "
        "COALESCE(SUM(stars=0 AND language=''), 0) lists_no_meta FROM repos"
    ).fetchone()
    lists_total = repo_stats["lists_total"]
    lists_no_meta = repo_stats["lists_no_meta"]
    tools_no_meta = row["tools_no_meta"]
    github_no_meta = row["github_no_meta"]
    nongithub_links = tools_no_meta - github_no_meta
    # Ile faktycznie jest do zrobienia — nie "narzędzi", tylko repozytoriów:
    # kilka narzędzi często wskazuje na to samo repo, a 404 już odpytaliśmy.
    repos_to_fetch = len(missing_repos(conn, priority=False))
    repo_meta = conn.execute("SELECT COUNT(*) FROM tool_repo_meta").fetchone()[0]
    alive = row["alive"]
    dead = row["dead"]
    unknown = row["unknown"]
    unknown_nongithub = row["unknown_nongithub"]
    readmes = 0
    readme_dir = BASE_DIR / "offline-db" / "data" / "readmes"
    if readme_dir.exists():
        readmes = sum(1 for _ in readme_dir.glob("*.md"))

    meta = {row["key"]: row["value"] for row in conn.execute("SELECT * FROM meta")}
    conn.close()

    def age(timestamp):
        """Znacznik jest w UTC, więc timegm — mktime interpretowałoby go lokalnie."""
        if not timestamp:
            return None
        try:
            stamp = calendar.timegm(time.strptime(timestamp, "%Y-%m-%d %H:%M:%SZ"))
        except ValueError:
            return None
        delta = max(0.0, time.time() - stamp)
        if delta < 90:
            return "przed chwilą" if pl else "just now"
        if delta < 3600:
            return f"{delta / 60:.0f} min temu" if pl else f"{delta / 60:.0f} min ago"
        if delta < 86400:
            return f"{delta / 3600:.1f} h temu" if pl else f"{delta / 3600:.1f} h ago"
        return f"{delta / 86400:.1f} dni temu" if pl else f"{delta / 86400:.1f} days ago"

    started = meta.get("enrich_started_at", "")
    running = bool(started) and started > meta.get("last_enrich", "")

    steps = []
    if running:
        steps.append({
            "id": "enrich",
            "label": "Trwa pobieranie metadanych narzędzi" if pl else "Tool metadata fetch in progress",
            "why": (f"start {started} ({age(started)}), cel {meta.get('enrich_limit', '?')} repozytoriów"
                   if pl else f"started {started} ({age(started)}), target {meta.get('enrich_limit', '?')} repos"),
            "command": "poczekaj albo przerwij (Ctrl+C) — postęp jest zapisywany" if pl else "wait or interrupt (Ctrl+C) — progress is saved",
        })
    if readmes < lists_total:
        steps.append({
            "id": "download",
            "label": "Pobrać brakujące README" if pl else "Download missing READMEs",
            "why": (f"{lists_total - readmes} list bez lokalnej kopii README"
                   if pl else f"{lists_total - readmes} lists without a local README copy"),
            "command": "./awesome refresh --download",
        })
    if lists_no_meta:
        steps.append({
            "id": "backfill",
            "label": "Uzupełnić metadane list" if pl else "Backfill list metadata",
            "why": (f"{lists_no_meta} list bez gwiazdek/języka"
                   if pl else f"{lists_no_meta} lists missing stars/language"),
            "command": "./awesome backfill",
        })
    if repos_to_fetch:
        steps.append({
            "id": "enrich",
            "label": "Pobrać metadane narzędzi" if pl else "Fetch tool metadata",
            "why": (f"{repos_to_fetch} repozytoriów GitHub do odpytania ({github_no_meta} narzędzi bez własnych gwiazdek)"
                   if pl else f"{repos_to_fetch} GitHub repos to query ({github_no_meta} tools without own stars)"),
            "command": "./awesome enrich",
        })
    if unknown_nongithub:
        steps.append({
            "id": "validate-nongithub",
            "label": "Sprawdzić linki spoza GitHuba" if pl else "Check non-GitHub links",
            "why": (f"{unknown_nongithub} linków poza GitHubem bez sprawdzenia (ręcznie, porcjami)"
                   if pl else f"{unknown_nongithub} unchecked non-GitHub links (manual, in batches)"),
            "command": "./awesome validate --non-github --limit 200 --loop --sleep 1",
        })
    last_build = meta.get("last_build", "")
    last_backfill = meta.get("last_backfill", "")
    last_enrich = meta.get("last_enrich", "")
    needs_build = (not last_build) or (
        bool(last_backfill) and last_backfill > last_build
    ) or (bool(last_enrich) and last_enrich > last_build)
    if needs_build:
        steps.append({
            "id": "build",
            "label": "Przebudować bazę" if pl else "Rebuild database",
            "why": "po backfill/enrichu albo po nowym buildzie" if pl else "after backfill/enrich or a new build",
            "command": "./awesome build",
        })

    return {
        "ready": True,
        "tools": row["tools"],
        "lists": row["lists"],
        "lists_total": lists_total,
        "mentions": mentions,
        "readmes": readmes,
        "lists_without_meta": lists_no_meta,
        "tools_without_own_meta": tools_no_meta,
        "github_without_own_meta": github_no_meta,
        "nongithub_links": nongithub_links,
        "repos_to_fetch": repos_to_fetch,
        "repo_meta": repo_meta,
        "alive": alive,
        "dead": dead,
        "unknown": unknown,
        "unknown_nongithub": unknown_nongithub,
        "last_build": meta.get("last_build", ""),
        "last_build_age": age(meta.get("last_build")),
        "last_build_seconds": meta.get("last_build_seconds", ""),
        "last_backfill": meta.get("last_backfill", ""),
        "last_backfill_age": age(meta.get("last_backfill")),
        "last_enrich": meta.get("last_enrich", ""),
        "last_enrich_age": age(meta.get("last_enrich")),
        "enrich_running": running,
        "enrich_started": started,
        "enrich_limit": meta.get("enrich_limit", ""),
        "db_size_mb": round(path.stat().st_size / 1048576, 1) if path.exists() else 0,
        "steps": steps,
    }


def render(status, lang="pl"):
    """Czytelny raport tekstowy (dla CLI)."""
    pl = str(lang).lower().startswith("pl")
    if not status.get("ready"):
        return [
            "Baza nie istnieje." if pl else "Database does not exist.",
            f"  DB: {status['db']}",
            "Kolejność:" if pl else "Next steps:",
            *[f"  {s['command']}" for s in status["steps"]],
        ]
    if pl:
        lines = [
            "Stan danych",
            f"  narzędzia:        {status['tools']:,} (unikalne URL)",
            f"  wzmianki:         {status['mentions']:,}",
            f"  listy:            {status['lists']} z {status['lists_total']} "
            f"(README lokalnie: {status['readmes']})",
            f"  linki:            żywe {status['alive']:,} / martwe {status['dead']:,} / nie sprawdzone {status.get('unknown', 0):,}",
            f"  poza GitHubem:    {status['nongithub_links']:,} "
            "(dokumentacja/artykuły — bez gwiazdek z definicji; "
            f"nie sprawdzone spoza GitHuba: {status.get('unknown_nongithub', 0):,})",
            f"  baza:             {status['db_size_mb']} MB",
            f"  ostatni build:    {status['last_build'] or '—'}"
            + (f" ({status['last_build_age']})" if status["last_build_age"] else ""),
            f"  ostatni backfill: {status['last_backfill'] or '—'}"
            + (f" ({status['last_backfill_age']})" if status["last_backfill_age"] else ""),
            f"  ostatni enrich:   {status['last_enrich'] or '—'}"
            + (f" ({status['last_enrich_age']})" if status["last_enrich_age"] else "")
            + ("  ← W TRAKCIE" if status.get("enrich_running") else ""),
        ]
    else:
        lines = [
            "Data status",
            f"  tools:            {status['tools']:,} (unique URLs)",
            f"  mentions:         {status['mentions']:,}",
            f"  lists:            {status['lists']} of {status['lists_total']} "
            f"(local READMEs: {status['readmes']})",
            f"  links:            alive {status['alive']:,} / dead {status['dead']:,} / unchecked {status.get('unknown', 0):,}",
            f"  non-GitHub:       {status['nongithub_links']:,} "
            "(docs/articles — no GitHub stars by definition; "
            f"unchecked non-GitHub: {status.get('unknown_nongithub', 0):,})",
            f"  database:         {status['db_size_mb']} MB",
            f"  last build:       {status['last_build'] or '—'}"
            + (f" ({status['last_build_age']})" if status["last_build_age"] else ""),
            f"  last backfill:    {status['last_backfill'] or '—'}"
            + (f" ({status['last_backfill_age']})" if status["last_backfill_age"] else ""),
            f"  last enrich:      {status['last_enrich'] or '—'}"
            + (f" ({status['last_enrich_age']})" if status["last_enrich_age"] else "")
            + ("  ← IN PROGRESS" if status.get("enrich_running") else ""),
        ]
    steps = status.get("steps") or []
    if steps:
        lines.append("")
        lines.append("To refresh (nothing runs automatically):" if not pl else "Do odświeżenia (nic nie działa samo):")
        for step in steps:
            lines.append(f"  - {step['label']}: {step['command']}")
            if step.get("why"):
                lines.append(f"      {step['why']}")
        lines.append("")
        has_enrich = any(s.get("id") == "enrich" for s in steps)
        if has_enrich:
            lines.append("Shortcut (instead of steps above): ./awesome refresh  |  Full (with enrich): ./awesome refresh --full" if not pl else "Skrót (zamiast kroków wyżej): ./awesome refresh  |  Pełne (z enrich): ./awesome refresh --full")
        else:
            lines.append("All at once: ./awesome refresh" if not pl else "Wszystko naraz: ./awesome refresh")
    else:
        lines.append("")
        lines.append("Everything is up to date. Nothing to refresh." if not pl else "Wszystko aktualne. Nic nie trzeba odświeżać.")
    return lines


SNAPSHOT_KEYS = [
    "tools", "mentions", "lists", "lists_total", "readmes",
    "alive", "dead", "nongithub_links", "db_size_mb",
    "repos_to_fetch", "github_without_own_meta", "lists_without_meta",
]


def snapshot_path(data_dir=None):
    return store.db_path(data_dir).parent / "status_snapshot.json"


def history_path(data_dir=None):
    return store.db_path(data_dir).parent / "status_history.jsonl"


def save_snapshot(status, data_dir=None):
    """Zapisz bieżący snapshot (ostatni + historia JSONL)."""
    if not status.get("ready"):
        return None
    snap = {k: status.get(k) for k in SNAPSHOT_KEYS}
    snap["saved_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    snap["last_build"] = status.get("last_build", "")
    snap["last_backfill"] = status.get("last_backfill", "")
    snap["last_enrich"] = status.get("last_enrich", "")
    path = snapshot_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        with history_path(data_dir).open("a", encoding="utf-8") as f:
            f.write(json.dumps(snap, ensure_ascii=False) + "\n")
    except OSError:
        pass
    return path


def load_snapshot(data_dir=None):
    path = snapshot_path(data_dir)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def diff_snapshot(current, previous, lang="pl"):
    """Porównaj dwa snapshoty. Zwraca listę zmian tekstowych."""
    if not current.get("ready") or not previous:
        return []
    pl = str(lang).lower().startswith("pl")
    lines = []
    prev_at = previous.get("saved_at", "?")
    lines.append(f"Porównanie z poprzednim snapshotem: {prev_at}" if pl else f"Compared to previous snapshot: {prev_at}")
    labels = {
        "tools": "narzędzia" if pl else "tools",
        "mentions": "wzmianki" if pl else "mentions",
        "lists": "listy w bazie" if pl else "lists in DB",
        "lists_total": "listy razem" if pl else "lists total",
        "readmes": "README lokalnie" if pl else "local READMEs",
        "alive": "linki żywe" if pl else "alive links",
        "dead": "linki martwe" if pl else "dead links",
        "nongithub_links": "poza GitHubem" if pl else "non-GitHub",
        "db_size_mb": "baza MB" if pl else "DB MB",
        "repos_to_fetch": "repo do enrich" if pl else "repos to enrich",
        "github_without_own_meta": "narzędzia GH bez meta" if pl else "GitHub tools without meta",
        "lists_without_meta": "listy bez meta" if pl else "lists without meta",
    }
    for key in SNAPSHOT_KEYS:
        old = previous.get(key)
        new = current.get(key)
        if old is None or new is None:
            continue
        if old == new:
            continue
        delta = new - old
        if isinstance(delta, float):
            lines.append(f"  {labels.get(key, key)}: {old:.1f} -> {new:.1f} ({delta:+.1f})")
        else:
            sign = "+" if delta > 0 else ""
            lines.append(f"  {labels.get(key, key)}: {old:,} -> {new:,} ({sign}{delta:,})")
    if len(lines) == 1:
        lines.append("  (brak zmian w kluczowych liczbach)" if pl else "  (no changes in key numbers)")
    return lines
