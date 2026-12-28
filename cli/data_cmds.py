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
