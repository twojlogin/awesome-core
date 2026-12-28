#!/usr/bin/env python3
"""core/validator.py — checks whether tool links are still alive.

For GitHub it uses batched GraphQL (40 repos per query), so validating
large sets takes minutes, not hours. Non-GitHub links are checked
optionally, one HEAD request at a time.
"""

import ipaddress
import json
import os
import socket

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
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def _validate_non_github(self, limit=None, verbose=True):
        rows = self.conn.execute(
            "SELECT url_norm, url, host FROM tools WHERE url_norm NOT LIKE 'github.com/%'"
            " AND alive IS NULL AND alive_reason = '' ORDER BY score DESC"
        ).fetchall()
        if limit:
            rows = rows[: int(limit)]
        # rozłóż tę samą domenę, żeby nie napierdalać w jeden host pod rząd
        by_host = {}
        for r in rows:
            h = (r["host"] or langmap.host_of(r["url"]) or "")
            by_host.setdefault(h, []).append(r)
        interleaved = []
        queues = list(by_host.values())
        while queues:
            next_q = []
            for q in queues:
                interleaved.append(q.pop(0))
                if q:
                    next_q.append(q)
            queues = next_q
        rows = interleaved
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
        host_last = {}
        host_gap = 2.0
        try:
            for row in rows:
                host = (row["host"] or langmap.host_of(row["url"]) or "")
                if host:
                    wait = host_gap - (time.time() - host_last.get(host, 0.0))
                    if wait > 0:
                        time.sleep(wait)
                ok, reason = self._check_one(row["url_norm"], row["url"], checked + 1, total, verbose)
                if ok is None:
                    deferred.append({"url_norm": row["url_norm"], "url": row["url"], "reason": reason})
                checked += 1
                host_last[host] = time.time()
                if checked % 25 == 0:
                    self.conn.commit()
                time.sleep(0.2)
            if deferred:
                self._save_retry_file(deferred)
                if verbose:
                    pl = lang.is_pl()
                    msg = (f"  odłożone na później (bez ponawiania w kółko): {len(deferred)} → {self.retry_file.name}"
                           if pl else f"  deferred for later (no retry loop): {len(deferred)} → {self.retry_file.name}")
                    print(msg, flush=True)
        finally:
            self.conn.commit()
        return checked

    @property
    def retry_file(self):
        return self.data_dir / "validate_retry.json"

    def _load_retry_file(self):
        if not self.retry_file.exists():
            return []
        try:
            data = json.loads(self.retry_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def _save_retry_file(self, items):
        # merge po url_norm, bez kasowania poprzednich odłożonych
        merged = {}
        for item in self._load_retry_file():
            key = item.get("url_norm") or item.get("url")
            if key:
                merged[key] = item
        for item in items:
            key = item.get("url_norm") or item.get("url")
            if key:
                merged[key] = item
        # zostaw tylko nierozwiązane
        merged = [v for v in merged.values() if not v.get("resolved")]
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.retry_file.write_text(
            json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def retry_deferred(self, limit=None, verbose=True):
        items = self._load_retry_file()
        if limit:
            items = items[: int(limit)]
        total = len(items)
        if verbose:
            pl = lang.is_pl()
            print((f"  do ponowienia: {total} linków z {self.retry_file.name}" if pl else f"  to retry: {total} links from {self.retry_file.name}"), flush=True)
        checked = 0
        host_last = {}
        host_gap = 2.0
        try:
            for item in items:
                host = langmap.host_of(item.get("url", "")) or ""
                if host:
                    wait = host_gap - (time.time() - host_last.get(host, 0.0))
                    if wait > 0:
                        time.sleep(wait)
                ok, reason = self._check_one(item.get("url_norm", ""), item.get("url", ""), checked + 1, total, verbose, prefix="retry")
                item["resolved"] = ok is not None
                item["reason"] = reason
                checked += 1
                host_last[host] = time.time()
                if checked % 25 == 0:
                    self.conn.commit()
                time.sleep(0.2)
            self._save_retry_file(items)
        finally:
            self.conn.commit()
        return checked

    def _check_one(self, url_norm, url, index, total, verbose, prefix=""):
        pl = lang.is_pl()
        tag = f"{prefix} " if prefix else ""
        if verbose:
            label = "sprawdzam" if pl else "checking"
            print(f"  [{index}/{total}] {tag}{label}: {url}", flush=True)
        ok, reason = self._check_url(url)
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

    @staticmethod
    def _safe_log_url(url):
        try:
            from urllib.parse import urlsplit, urlunsplit
            p = urlsplit(str(url))
            # query/fragment mogą nieść tokeny; nie zapisujemy ich
            return urlunsplit((p.scheme, p.netloc, p.path, "", ""))
        except (ValueError, AttributeError, TypeError):
            return ""

    def _log_nongithub(self, url_norm, url, alive, reason):
        safe_url = self._safe_log_url(url)
        row = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "url": safe_url,
            "url_norm": self._safe_log_url(url_norm) or url_norm.split("?", 1)[0].split("#", 1)[0],
            "host": langmap.host_of(url),
            "alive": alive,
            "reason": reason,
        }
        path = self.data_dir / "validate_nongithub.jsonl"
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.stat().st_size > 10 * 1024 * 1024:
                rot = path.with_suffix(".jsonl.1")
                if rot.exists():
                    rot.unlink()
                path.rename(rot)
        except OSError:
            pass
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    @staticmethod
    def _is_blocked_host(host):
        h = (host or "").strip().lower().strip(".")
        if not h:
            return True
        if h in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
            return True
        if h.endswith(".localhost") or h.endswith(".local") or h.endswith(".internal"):
            return True
        # IP literal (v4/v6)
        ip_text = h[1:-1] if h.startswith("[") and h.endswith("]") else h
        try:
            ip = ipaddress.ip_address(ip_text)
        except ValueError:
            return False
        return (
            ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
            or ip.is_reserved or ip.is_unspecified
            or ip_text in {"169.254.169.254", "100.100.100.200"}
        )

    @staticmethod
    def _resolves_to_blocked(host):
        h = (host or "").strip().lower().strip(".")
        if not h:
            return True
        # literal już sprawdzony
        ip_text = h[1:-1] if h.startswith("[") and h.endswith("]") else h
        try:
            ipaddress.ip_address(ip_text)
            return False
        except ValueError:
            pass
        result = {}

        def _lookup():
            try:
                result["infos"] = socket.getaddrinfo(h, None)
            except OSError:
                result["error"] = True

        t = __import__("threading").Thread(target=_lookup, daemon=True)
        t.start()
        t.join(timeout=5)
        if t.is_alive():
            return None  # timeout DNS: odłóż
        if result.get("error"):
            return None  # nie wiadomo: potraktuj jako błąd do odłożenia
        for info in result.get("infos", []):
            sockaddr = info[4]
            ip_text = sockaddr[0]
            try:
                ip = ipaddress.ip_address(ip_text)
            except ValueError:
                continue
            if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                    or ip.is_reserved or ip.is_unspecified):
                return True
        return False

    @staticmethod
    def _check_url(url):
        from urllib.parse import urljoin, urlsplit
        current = str(url)
        for _ in range(5):
            parts = urlsplit(current)
            scheme = (parts.scheme or "").lower()
            if scheme not in {"http", "https"}:
                return False, "bad_scheme"
            host = langmap.host_of(current)
            if not host or host in {"[", "]"}:
                try:
                    host = (parts.hostname or "").strip().lower()
                except (ValueError, AttributeError):
                    host = ""
            if not host:
                return False, "bad_url"
            if Validator._is_blocked_host(host):
                return False, "blocked_host"
            resolved_blocked = Validator._resolves_to_blocked(host)
            if resolved_blocked is True:
                return False, "blocked_host"
            if resolved_blocked is None:
                return None, "dns_error"
            try:
                result = subprocess.run(
                    ["curl", "-sS", "-o", "/dev/null", "--max-time", "15",
                     "--max-redirs", "0", "--proto", "=http,https",
                     "-w", "%{http_code}\n%{redirect_url}", current],
                    capture_output=True, text=True, timeout=20,
                )
            except (OSError, subprocess.SubprocessError):
                return None, "error"
            lines = (result.stdout or "").splitlines()
            status = (lines[0].strip()[-3:] if lines else "")
            location = lines[1].strip() if len(lines) > 1 else ""
            if status == "200":
                return True, "ok"
            if status in {"301", "302", "303", "307", "308"}:
                if not location:
                    return True, "redirect"
                current = urljoin(current, location)
                continue
            if status in {"404", "410"}:
                return False, f"http_{status}"
            if status in {"401", "403", "405", "429"}:
                return None, f"http_{status}"
            if status.startswith("5") or status in {"000", ""}:
                return None, f"http_{status or '000'}"
            return False, f"http_{status}"
        return True, "redirect"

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


def summarize_nongithub_log(data_dir=None, top=15):
    """Podsumowanie logu validate_nongithub.jsonl (same liczby)."""
    from collections import Counter
    base = Path(data_dir) if data_dir else BASE_DIR / "data"
    path = base / "validate_nongithub.jsonl"
    if not path.exists():
        return {"ready": False, "path": str(path), "total": 0}

    total = alive_n = dead_n = unknown_n = 0
    reasons = Counter()
    hosts = Counter()
    dead_hosts = Counter()
    unknown_hosts = Counter()
    for line in path.open("r", encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        total += 1
        host = row.get("host") or "?"
        reason = row.get("reason") or "?"
        alive = row.get("alive")
        hosts[host] += 1
        reasons[reason] += 1
        if alive == 1:
            alive_n += 1
        elif alive == 0:
            dead_n += 1
            dead_hosts[host] += 1
        else:
            unknown_n += 1
            unknown_hosts[host] += 1

    def top_items(counter):
        return [{"name": k, "count": v} for k, v in counter.most_common(top)]

    return {
        "ready": True,
        "path": str(path),
        "total": total,
        "alive": alive_n,
        "dead": dead_n,
        "unknown": unknown_n,
        "reasons": top_items(reasons),
        "hosts": top_items(hosts),
        "dead_hosts": top_items(dead_hosts),
        "unknown_hosts": top_items(unknown_hosts),
    }
