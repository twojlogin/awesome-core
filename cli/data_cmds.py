#!/usr/bin/env python3
"""Data/download commands split out of cli/commands.py."""

import json
import subprocess
from pathlib import Path

from cli import commands as c

BASE_DIR = Path(__file__).resolve().parent.parent


def cmd_fetch(repo_str):
    from core import store
    from core.readmes import safe_readme_path
    ui_pl = c.cli_is_pl()

    if "/" not in repo_str:
        print("Użycie: awesome fetch owner/repo" if ui_pl else "Usage: awesome fetch owner/repo")
        return
    owner, name = repo_str.split("/", 1)
    full = f"{owner}/{name}"
    readme_file = safe_readme_path(c.README_DIR, owner, name)
    if readme_file is None:
        print("Nieprawidłowa nazwa repo." if ui_pl else "Invalid repo name.")
        return
    if readme_file.exists():
        print(f"{'Już pobrane' if ui_pl else 'Already downloaded'}: {full}")
        return
    readme_file.parent.mkdir(parents=True, exist_ok=True)
    for branch in ("main", "master"):
        result = subprocess.run(
            ["curl", "-f", "-s", "-o", str(readme_file), "-w", "%{http_code}",
             "--max-redirs", "0", "--proto", "=http,https",
             f"https://raw.githubusercontent.com/{full}/{branch}/README.md"],
            capture_output=True, text=True, timeout=30,
        )
        if result.stdout.strip() == "200":
            try:
                index = json.loads(c.INDEX_FILE.read_text(encoding="utf-8")) if c.INDEX_FILE.exists() else {}
            except (OSError, ValueError):
                index = {}
            index[full] = {"owner": owner, "name": name, "readme_downloaded": True}
            try:
                c.INDEX_FILE.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
            conn = store.connect()
            try:
                store.upsert_repo(conn, full, {"readme_downloaded": True})
                store.mark_readme(conn, full, True)
                conn.commit()
            finally:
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
    ui_pl = c.cli_is_pl()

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
    import sys, subprocess
    args = [sys.executable, str(BASE_DIR / "extract_tools.py")]
    if export:
        args.extend(["--export", export])
    return subprocess.run(args, cwd=str(BASE_DIR), check=False).returncode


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
            pl = c.cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break
        if not loop:
            break
        try:
            import time
            time.sleep(max(0, int(sleep_s)))
        except KeyboardInterrupt:
            pl = c.cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break


def cmd_doctor():
    """"coś nie działa" → jedna komenda z gotową odpowiedzią."""
    from core import doctor
    ui_pl = c.cli_is_pl()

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


def cmd_status(args=None):
    """Pokaż, co mamy w bazie i co warto odświeżyć. Czytelne dla początkujących."""
    from core import status as status_mod

    args = args or []
    lang = c.cli_lang(args)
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


def _free_port(default=5001):
    import socket

    for candidate in range(default, default + 50):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    return default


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
    c.sys.path.insert(0, str(BASE_DIR / "web"))
    from app import app

    if port is None:
        port = _free_port()
    ui_pl = c.cli_is_pl()
    url = f"http://localhost:{port}"
    print(f"{'Uruchamiam Flask na' if ui_pl else 'Starting Flask at'} {url}")
    if background:
        log_path = BASE_DIR / "data" / "web.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        pid = c.os.fork()
        if pid > 0:
            print((f"Działa w tle (PID {pid}). Log: {log_path}") if ui_pl else (f"Running in background (PID {pid}). Log: {log_path}"))
            print((f"Zatrzymaj: kill {pid}") if ui_pl else (f"Stop: kill {pid}"))
            return
        # child: detach stdio to log
        with open(log_path, "ab") as logf:
            c.os.dup2(logf.fileno(), 1)
            c.os.dup2(logf.fileno(), 2)
        try:
            devnull = c.os.open(c.os.devnull, c.os.O_RDONLY)
            c.os.dup2(devnull, 0)
            c.os.close(devnull)
        except OSError:
            pass
    app.run(debug=False, port=port)


def cmd_tui():
    from cli.tui import run_tui

    run_tui()


def cmd_stats(repo_db, tools_db, curator):
    ui_pl = c.cli_is_pl()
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
    ui_pl = c.cli_is_pl()
    result = curator.install_tool(tool_name)
    if result["status"] == "installed":
        print((f"Zainstalowano: {result['path']}" if ui_pl else f"Installed: {result['path']}"))
    elif result["status"] == "already_installed":
        print((f"Już zainstalowane: {result['path']}" if ui_pl else f"Already installed: {result['path']}"))
    else:
        print((f"Błąd: {result.get('message')}" if ui_pl else f"Error: {result.get('message')}"))


def cmd_uninstall(curator, tool_name):
    ui_pl = c.cli_is_pl()
    result = curator.uninstall_tool(tool_name)
    if result["status"] == "uninstalled":
        print("Odinstalowano." if ui_pl else "Uninstalled.")
    else:
        print((f"Błąd: {result.get('message')}" if ui_pl else f"Error: {result.get('message')}"))


def cmd_installed(curator):
    ui_pl = c.cli_is_pl()
    installed = curator.list_installed()
    if not installed:
        print("\nBrak zainstalowanych narzędzi." if ui_pl else "\nNo installed tools.")
        return
    print((f"\nZainstalowane ({len(installed)}):") if ui_pl else f"\nInstalled ({len(installed)}):")
    for name, info in installed.items():
        print(f"  {name} — {info['method']} — {info['path']}")


def cmd_audit(db, name, online=False):
    from core.trust import assess_repo, audit_repo, github_token
    ui_pl = c.cli_is_pl()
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


def cmd_random(db):
    ui_pl = c.cli_is_pl()
    tools = db.random(5)
    print("\nLosowe narzędzia:" if ui_pl else "\nRandom tools:")
    c.print_tools(tools, 5)


def cmd_repos(db, query):
    ui_pl = c.cli_is_pl()
    print(f"\n{'Szukaj list' if ui_pl else 'Search lists'}: {query}")
    results = db.search(query, limit=20)
    print(f"{'Znaleziono' if ui_pl else 'Found'}: {len(results)}\n")
    for i, (repo, _matches) in enumerate(results, 1):
        print(f"  {i:2d}. {repo['full_name']}  {repo['stars']}★  {repo.get('language') or '?'}")
        if repo.get("description"):
            print(f"      {repo['description'][:90]}")
        print(f"      {'jakość' if ui_pl else 'quality'} {repo.get('quality', 0):.2f} | {repo.get('unique_tool_count', 0)} {'narzędzi' if ui_pl else 'tools'}")


def cmd_demo(repo_db, tools_db):
    ui_pl = c.cli_is_pl()
    print("\n=== Awesome Core — demo offline ===")
    stats = tools_db.stats()
    if not stats["total"]:
        print("Brak lokalnych danych: ./download.sh awesome-list && python3 extract_tools.py" if ui_pl else "No local data: ./download.sh awesome-list && python3 extract_tools.py")
        return
    if ui_pl:
        pl = c.cli_is_pl()
        print((f"Narzędzia: {stats['total']} | list: {stats['lists']} | języki: {stats['langs']}") if pl else (f"Tools: {stats['total']} | lists: {stats['lists']} | languages: {stats['langs']}"))
        print("\n1) Szukanie OSINT:")
    else:
        print(f"Tools: {stats['total']} | lists: {stats['lists']} | languages: {stats['langs']}")
        print("\n1) OSINT search:")
    c.print_tools(tools_db.search("osint", limit=3), 3, show_url=False)
    print("\n2) PowerShell on Windows:" if not ui_pl else "\n2) PowerShell pod Windows:")
    c.print_tools(
        tools_db.search("powershell", limit=3, lang="PowerShell", platform="windows"),
        3, show_url=False,
    )
    print("\n3) Zgodność kuratorów (najwięcej niezależnych list):" if ui_pl else "\n3) Curator consensus (most independent lists):")
    c.print_tools(tools_db.top_consensus(limit=3), 3, show_url=False)
    print("\n4) Niedoceniane perełki:" if ui_pl else "\n4) Underrated gems:")
    c.print_tools(tools_db.underrated(limit=3), 3, show_url=False)
    print("\nDalej: ./awesome why <nazwa> | ./awesome langs | ./awesome tui" if ui_pl else "\nNext: ./awesome why <name> | ./awesome langs | ./awesome tui")
