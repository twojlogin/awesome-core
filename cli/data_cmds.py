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
