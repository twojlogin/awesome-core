#!/usr/bin/env python3
"""core/validator.py — checks whether tool links are still alive.

For GitHub it uses batched GraphQL (40 repos per query), so validating
large sets takes minutes, not hours. Non-GitHub links are checked
optionally, one HEAD request at a time.
"""

import json
import os

from core import lang
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import enrich, langmap, store

BASE_DIR = Path(__file__).parent.parent


class Validator:
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else BASE_DIR / "data"
        self.report_file = self.data_dir / "validation_report.json"
        self._conn = None

    @property
    def conn(self):
        if self._conn is None:
            self._conn = store.connect(self.data_dir)
        return self._conn

    def _github_pending(self, limit=None):
        return enrich.missing_repos(self.conn, limit=limit)

    def validate_all(self, limit=None, non_github=False, verbose=True):
        """Uzupełnia brakujące metadane GitHub i (opcjonalnie) sprawdza resztę."""
        started = time.perf_counter()
        found = 0
        pending_github = self._github_pending(limit=limit)
        if pending_github:
            found = enrich.enrich(limit=limit, verbose=verbose) or 0
        elif verbose and not non_github:
            pl = lang.is_pl()
            print("Wszystkie repozytoria narzędzi mają już metadane." if pl else "All tool repositories already have metadata.")
        elif verbose and non_github:
            pl = lang.is_pl()
            print("Metadane narzędzi GitHub są kompletne — sprawdzam linki spoza GitHuba." if pl else "GitHub tool metadata is complete — checking non-GitHub links.")
        checked_non_github = 0
        if non_github:
            checked_non_github = self._validate_non_github(limit=limit, verbose=verbose)

        report = self._report(found, checked_non_github, time.perf_counter() - started)
        self.report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def _validate_non_github(self, limit=None, verbose=True):
        rows = self.conn.execute(
            "SELECT url_norm, url, host FROM tools WHERE url_norm NOT LIKE 'github.com/%'"
            " AND alive IS NULL ORDER BY (alive_reason = '') DESC, score DESC"
        ).fetchall()
        if limit:
            rows = rows[: int(limit)]
        total = len(rows)
        if verbose:
            pl = lang.is_pl()
            print((f"  do sprawdzenia: {total} linków (nie-GitHub)" if pl else f"  to check: {total} links (non-GitHub)"), flush=True)
            hosts = {}
            for r in rows:
                h = (r["host"] or langmap.host_of(r["url"]) or "?")
                hosts[h] = hosts.get(h, 0) + 1
            top = sorted(hosts.items(), key=lambda x: (-x[1], x[0]))[:10]
            if len(top) > 1:
                print(("  top domeny w tej partii:" if pl else "  top domains in this batch:"), flush=True)
                for h, n in top:
                    print(f"    {n:>5}  {h}", flush=True)
        checked = 0
        deferred = []
        try:
            for row in rows:
                ok, reason = self._check_one(row["url_norm"], row["url"], checked + 1, total, verbose)
                if ok is None:
                    deferred.append({"url_norm": row["url_norm"], "url": row["url"], "reason": reason})
                checked += 1
                if checked % 25 == 0:
                    self.conn.commit()
                time.sleep(0.05)
            if deferred:
                self._save_retry_file(deferred)
                if verbose:
                    pl = lang.is_pl()
                    msg = (f"  ponawiam {len(deferred)} linków z błędem (zapisane też do {self.retry_file.name})"
                           if pl else f"  retrying {len(deferred)} failed links (also saved to {self.retry_file.name})")
                    print(msg, flush=True)
                for i, item in enumerate(deferred, 1):
                    ok, reason = self._check_one(item["url_norm"], item["url"], i, len(deferred), verbose, prefix="retry")
                    if ok is not None:
                        item["resolved"] = True
                        item["reason"] = reason
                    else:
                        item["resolved"] = False
                        item["reason"] = reason
                    time.sleep(0.05)
                self._save_retry_file([d for d in deferred if not d.get("resolved")])
        finally:
            self.conn.commit()
        return checked

    @property
    def retry_file(self):
        return self.data_dir / "validate_retry.json"

    def _save_retry_file(self, items):
        self.retry_file.write_text(
            json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def _check_one(self, url_norm, url, index, total, verbose, prefix=""):
        pl = lang.is_pl()
        tag = f"{prefix} " if prefix else ""
        if verbose:
            label = "sprawdzam" if pl else "checking"
            print(f"  [{index}/{total}] {tag}{label}: {url}", flush=True)
        ok, reason = self._check_with_retries(url, verbose=verbose)
        alive = None if ok is None else (1 if ok else 0)
        self.conn.execute(
            "UPDATE tools SET alive=?, alive_reason=? WHERE url_norm=?",
            (alive, reason, url_norm),
        )
        self._log_nongithub(url_norm, url, alive, reason)
        if verbose:
            mark = "OK" if alive == 1 else ("dead" if alive == 0 else "?")
            print(f"           -> {mark} ({reason})", flush=True)
        return ok, reason

    def _log_nongithub(self, url_norm, url, alive, reason):
        row = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "url": url,
            "url_norm": url_norm,
            "host": langmap.host_of(url),
            "alive": alive,
            "reason": reason,
        }
        path = self.data_dir / "validate_nongithub.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _check_with_retries(self, url, attempts=3, delay=1.0, verbose=False):
        last = (None, "error")
        for i in range(attempts):
            ok, reason = self._check_url(url)
            if ok is not None:
                return ok, reason
            last = (None, reason)
            if i + 1 < attempts:
                if verbose:
                    pl = lang.is_pl()
                    msg = (f"           ... próba {i + 1}/{attempts} nieudana ({reason}), ponawiam"
                           if pl else f"           ... attempt {i + 1}/{attempts} failed ({reason}), retrying")
                    print(msg, flush=True)
                time.sleep(delay)
        return last

    @staticmethod
    def _check_url(url):
        host = langmap.host_of(url)
        if not host:
            return False, "bad_url"
        try:
            result = subprocess.run(
                ["curl", "-sS", "-o", "/dev/null", "-L", "--max-time", "15",
                 "-w", "%{http_code}", url],
                capture_output=True, text=True, timeout=20,
            )
        except (OSError, subprocess.SubprocessError):
            return None, "error"
        status = (result.stdout or "").strip()[-3:]
        if status == "200":
            return True, "ok"
        if status in {"301", "302", "307", "308"}:
            return True, "redirect"
        if status in {"404", "410"}:
            return False, f"http_{status}"
        if status in {"401", "403", "405", "429"}:
            return None, f"http_{status}"
        if status.startswith("5") or status in {"000", ""}:
            return None, f"http_{status or '000'}"
        return False, f"http_{status}"

    def _report(self, github_found, non_github_checked, seconds):
        row = self.conn.execute(
            "SELECT COUNT(*) total,"
            " SUM(CASE WHEN alive = 1 THEN 1 ELSE 0 END) alive,"
            " SUM(CASE WHEN alive = 0 THEN 1 ELSE 0 END) dead,"
            " SUM(CASE WHEN alive IS NULL THEN 1 ELSE 0 END) unknown"
            " FROM tools"
        ).fetchone()
        return {
            "total": row["total"] or 0,
            "alive": row["alive"] or 0,
            "dead": row["dead"] or 0,
            "unknown": row["unknown"] or 0,
            # Wynik tego przebiegu, nie całej bazy. Wcześniej "results" podawało
            # globalne sumy, więc "Sprawdzono: 3" stało obok "Żywe: 100360" i
            # wyglądało, jakbym sprawdził 100 tysięcy linków.
            "results": {
                "alive": github_found or 0,
                "dead": 0,
                "rate_limited": 0,
                "error": non_github_checked,
            },
            "total_checked": (github_found or 0) + (non_github_checked or 0),
            "github_found": github_found or 0,
            "non_github_checked": non_github_checked or 0,
            "seconds": round(seconds, 1),
        }

    def validate_sample(self, n=100):
        return self.validate_all(limit=int(n))

    def get_stats(self):
        report = self._report(0, 0, 0.0)
        return {
            "total": report["total"],
            "alive": report["alive"],
            "dead": report["dead"],
            "unknown": report["unknown"],
        }

    def get_alive_tools(self, min_stars=0, limit=200):
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT name, url, lang, source_repo, tool_stars, score FROM tools"
                " WHERE alive = 1 AND COALESCE(tool_stars, source_stars) >= ?"
                " ORDER BY score DESC LIMIT ?",
                (min_stars, limit),
            )
        ]

    def get_dead_tools(self, limit=200):
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT name, url, source_repo, alive_reason FROM tools"
                " WHERE alive = 0 ORDER BY lists_count DESC LIMIT ?",
                (limit,),
            )
        ]
