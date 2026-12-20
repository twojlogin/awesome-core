#!/usr/bin/env python3
"""core/doctor.py — „coś nie działa" w jednym miejscu, z gotowym wyjściem.

Skargi w stylu „nie wiem czemu nie działa" kosztują więcej niż kod, który
je powoduje. Ten moduł sprawdza środowisko i zwraca listę problemów razem
z konkretną akcją, więc odpowiedź brzmi „wpisz to", a nie „przeszukaj
internet". Każdy punkt ma status: ok / warn / fail.
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

OK = "ok"
WARN = "warn"
FAIL = "fail"


def _check(status, name, detail, action=""):
    return {"status": status, "name": name, "detail": detail, "action": action}


def run(base_dir=None, network=True):
    """Zwraca listę punktów. network=False pomija kontakt z siecią (testy)."""
    from core import api

    pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
    base = Path(base_dir or BASE_DIR)
    points = []

    version = sys.version_info
    points.append(_check(
        OK if version >= (3, 8) else FAIL,
        f"Python {version.major}.{version.minor}",
        ("wymagane 3.8 lub nowsze" if version >= (3, 8) else "za stary") if pl else ("3.8+ required" if version >= (3, 8) else "too old"),
        "" if version >= (3, 8) else ("Zainstaluj Pythona 3.8+ i uruchom ponownie" if pl else "Install Python 3.8+ and run again")))

    points.append(_check(
        OK, "GitHub access" if not pl else "Dostęp do GitHuba", api.describe(),
        "" if api.token() else ("Działa bez tego, ale wolniej" if pl else "Works without it, but slower")))

    db_file = base / "data" / "awesome.db"
    if not db_file.exists():
        points.append(_check(FAIL, "Database" if not pl else "Baza", (f"missing file {db_file}" if not pl else f"nie ma pliku {db_file}"),
                             "./awesome start"))
    else:
        try:
            from core import store

            conn = store.connect(base / "data", read_only=True)
            tools = conn.execute("SELECT COUNT(*) FROM tools").fetchone()[0]
            repos = conn.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
            from core.enrich import missing_repos

            todo = len(missing_repos(conn, priority=False))
            conn.close()
            if tools == 0:
                points.append(_check(FAIL, "Database" if not pl else "Baza", "empty — 0 tools" if not pl else "pusta — 0 narzędzi",
                                     "./awesome build"))
            else:
                points.append(_check(OK, "Database" if not pl else "Baza",
                                     f"{tools:,} tools from {repos} lists" if not pl else f"{tools:,} narzędzi z {repos} list"))
                points.append(_check(
                    OK if todo == 0 else WARN,
                    "Tool metadata" if not pl else "Metadane narzędzi",
                    ("all repos fetched" if todo == 0 else f"{todo} repos to fetch") if not pl else ("wszystkie repozytoria odpytane" if todo == 0 else f"{todo} repozytoriów do odpytania"),
                    "" if todo == 0 else "./awesome enrich"))
        except Exception as exc:  # baza uszkodzona — nie wywalaj doctora
            points.append(_check(FAIL, "Database" if not pl else "Baza", (f"cannot open: {exc}" if not pl else f"nie da się otworzyć: {exc}"),
                                 "mv data/awesome.db data/old.db && ./awesome build"))

    readmes = base / "offline-db" / "data" / "readmes"
    count = len(list(readmes.glob("*.md"))) if readmes.exists() else 0
    points.append(_check(
        OK if count else WARN, "List READMEs" if not pl else "README list",
        (f"{count} files locally" if count else "missing — DB builds temporarily without them") if not pl else (f"{count} plików lokalnie" if count else "brak — baza buduje się tymczasowo bez nich"),
        "" if count else "./awesome download"))

    try:
        import flask

        flask_ok, flask_detail = True, "Flask available" if not pl else "Flask dostępny"
    except ImportError:
        flask_ok = None
        flask_detail = "Flask not importable" if not pl else "Flask nie importuje się"
    if flask_ok is None:
        points.append(_check(
            WARN, "Web UI", flask_detail,
            "./awesome web   # creates venv and installs automatically" if not pl else "./awesome web   # utworzy venv i zainstaluje samo"))

    for name in ("data", "offline-db"):
        path = base / name
        writable = not path.exists() or os.access(path, os.W_OK)
        points.append(_check(
            OK if writable else FAIL, f"{'Directory' if not pl else 'Katalog'} {name}",
            ("writable" if writable else "not writable") if not pl else ("zapisywalny" if writable else "brak praw zapisu"),
            "" if writable else (f"check permissions for {path}" if not pl else f"sprawdź uprawnienia do {path}")))

    if network:
        reachable = api.get_json("/rate_limit", retries=1) is not None
        points.append(_check(
            OK if reachable else WARN, "Network to api.github.com" if not pl else "Sieć do api.github.com",
            ("responding" if reachable else "no response") if not pl else ("odpowiada" if reachable else "brak odpowiedzi"),
            "" if reachable else
            ("Works offline after first download; on first run check network or proxy" if not pl else
             "Działa offline po pierwszym pobraniu; przy pierwszym starcie sprawdź sieć albo proxy")))

    return points


def summary(points):
    """Blok do wklejenia w zgłoszeniu błędu — bez sekretów."""
    pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
    lines = ["awesome doctor —", f"python: {sys.version.split()[0]}",
             f"{'platforma' if pl else 'platform'}: {sys.platform}"]
    lines += [f"  [{p['status']}] {p['name']}: {p['detail']}"
              for p in points]
    return "\n".join(lines)