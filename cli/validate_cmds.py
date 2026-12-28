#!/usr/bin/env python3
"""Validate commands split out of cli/commands.py."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _get_helpers():
    # lazy import to avoid circular import at module load
    from cli import commands as c
    return c


def cmd_validate_report(args=None):
    c = _get_helpers()
    from core.validator import summarize_nongithub_log
    args = list(args or [])
    top = c._int_arg(c._flag(args, "--top"), 15, 1)
    report = summarize_nongithub_log(data_dir=BASE_DIR / "data", top=top)
    pl = c.cli_is_pl()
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
    pl = _get_helpers().cli_is_pl()
    print((f"\nPonowiono: {checked}") if pl else (f"\nRetried: {checked}"))


def cmd_validate(limit=None, non_github=False, loop=False, sleep_s=1):
    c = _get_helpers()
    from core.validator import Validator

    while True:
        try:
            report = Validator().validate_all(limit=limit, non_github=non_github)
        except KeyboardInterrupt:
            pl = c.cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break
        pl = c.cli_is_pl()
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
            pl = c.cli_is_pl()
            print("Brak nowych do sprawdzenia. Kończę pętlę." if pl else "Nothing new to check. Stopping loop.")
            break
        try:
            import time
            time.sleep(max(0, int(sleep_s)))
        except KeyboardInterrupt:
            pl = c.cli_is_pl()
            print("\nPrzerwano pętlę." if pl else "\nLoop interrupted.")
            break
