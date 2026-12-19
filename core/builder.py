#!/usr/bin/env python3
"""core/builder.py — buduje bazę SQLite z pobranych README."""

import json
import os
import sqlite3
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from core import clones as clones_mod
from core import langmap, parser, scoring, store

BASE_DIR = Path(__file__).parent.parent


INDEX_FILE = BASE_DIR / "offline-db" / "data" / "index.json"


README_DIR = BASE_DIR / "offline-db" / "data" / "readmes"


def _log(verbose, message):
    if verbose:
        print(message, flush=True)


def load_index_entries(index_file=None):
    path = Path(index_file) if index_file else INDEX_FILE
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [(k, v) for k, v in data.items() if isinstance(v, dict)]


def sync_repos(conn, verbose=True, index_file=None, readme_dir=None):
    """Synchronizuje offline-db/data/index.json + katalog READMEs z tabelą repos."""
    readme_root = Path(readme_dir) if readme_dir else README_DIR
    entries = dict(load_index_entries(index_file))
    files = {}
    if readme_root.exists():
        for path in readme_root.glob("*.md"):
            files[path.stem] = path

    added = updated = 0
    for full_name, entry in entries.items():
        clean, meta = store.sanitize_index_entry({**entry, "full_name": full_name})
        owner = entry.get("owner") or (full_name.split("/")[0] if "/" in full_name else "")
        name = entry.get("name") or (full_name.split("/")[1] if "/" in full_name else "")
        readme = readme_root / f"{owner}__{name}.md"
        exists = readme.exists()
        before = store.get_repo(conn, full_name)
        changed = store.upsert_repo(conn, full_name, meta)
        if exists:
            store.mark_readme(conn, full_name, True)
        if before is None and changed:
            added += 1
        elif changed:
            updated += 1

    for stem, path in files.items():
        full_name = _full_name_from_file(stem)
        if not full_name or full_name in entries:
            continue
        if store.get_repo(conn, full_name) is None:
            if store.upsert_repo(conn, full_name, {}):
                added += 1
        store.mark_readme(conn, full_name, True)

    conn.commit()
    _log(verbose, f"  repo: {added} nowych, {updated} zaktualizowanych")
    return added + updated


def _full_name_from_file(stem):
    if "__" not in stem:
        return None
    owner, name = stem.split("__", 1)
    return f"{owner}/{name}"


def _carry_over(conn, source_schema=None):
    """Zachowuje alive / alive_reason / first_seen z poprzedniego buildu.

    source_schema: np. 'old_db' gdy odczyt z podłączonej starej bazy.
    """
    carried = {}
    table = f"{source_schema}.tools" if source_schema else "tools"
    try:
        rows = conn.execute(
            f"SELECT url_norm, alive, alive_reason, first_seen FROM {table}"
        ).fetchall()
    except Exception:
        return carried
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for row in rows:
        carried[row["url_norm"]] = (
            row["alive"],
            row["alive_reason"] or "",
            row["first_seen"] or now,
        )
    return carried


def _table_columns(conn, table, schema=None):
    try:
        return [r[1] for r in conn.execute(f"PRAGMA {schema}.table_info({table})" if schema else f"PRAGMA table_info({table})")]
    except Exception:
        return []


def _copy_table(conn, table, old_schema="old_db"):
    """Kopiuje wiersze po wspólnych kolumnach (odporne na różnice schematu)."""
    try:
        old_cols = set(_table_columns(conn, table, old_schema))
        new_cols = set(_table_columns(conn, table, None))
    except Exception:
        return 0
    if not old_cols or not new_cols:
        return 0
    cols = [c for c in _table_columns(conn, table, None) if c in old_cols]
    if not cols:
        return 0
    col_list = ",".join(cols)
    try:
        conn.execute(
            f"INSERT OR REPLACE INTO {table} ({col_list}) "
            f"SELECT {col_list} FROM {old_schema}.{table}"
        )
        return conn.execute(f"SELECT changes()").fetchone()[0]
    except Exception:
        return 0


def _preserve_persistent_state(conn, old_db_path):
    """Przenosi metadane/cache ze starej bazy do tymczasowej (atomowy build).

    Zachowuje: tool_repo_meta (enrich), metadane list w repos (backfill),
    list_fetch_state (retry_after), meta (last_enrich/backfill itp.).
    """
    if not old_db_path or not Path(old_db_path).exists():
        return {}
    try:
        conn.execute("ATTACH DATABASE ? AS old_db", (str(old_db_path),))
    except Exception:
        return {}
    stats = {}
    try:
        # meta i stany fetch/enrich/backfill
        stats["meta"] = _copy_table(conn, "meta")
        stats["tool_repo_meta"] = _copy_table(conn, "tool_repo_meta")
        stats["list_fetch_state"] = _copy_table(conn, "list_fetch_state")
        stats["suspected_farms"] = _copy_table(conn, "suspected_farms")
        # metadane list (backfill) - wstaw stare wiersze, sync_repos je uzupełni
        stats["repos"] = _copy_table(conn, "repos")
        # alive/first_seen z poprzednich tools do carry-over
        carried = _carry_over(conn, source_schema="old_db")
        conn.commit()
    except Exception:
        carried = {}
    finally:
        try:
            conn.execute("DETACH DATABASE old_db")
        except Exception:
            pass
    return {"copied": stats, "carried": carried}


def _best_mention(existing, candidate):
    def key(m):
        return (
            1 if langmap.has_description(m["description"]) else 0,
            min(len(m["description"] or ""), 120),
            m["repo_stars"],
            0 if m["junk"] else 1,
            -len(m["name"] or ""),
        )

    return candidate if key(candidate) > key(existing) else existing


def _drop_bulk_indexes(conn):
    names = [
        "idx_tools_urlnorm", "idx_tools_lang", "idx_tools_platform", "idx_tools_section",
        "idx_tools_source", "idx_tools_score", "idx_tools_stars", "idx_tools_alive",
        "idx_tools_lists", "idx_tools_name", "idx_mentions_repo", "idx_similarity_clone",
    ]
    for name in names:
        try:
            conn.execute(f"DROP INDEX IF EXISTS {name}")
        except Exception:
            pass


def _create_bulk_indexes(conn):
    stmts = [
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_tools_urlnorm ON tools(url_norm)",
        "CREATE INDEX IF NOT EXISTS idx_tools_lang ON tools(lang, score DESC)",
        "CREATE INDEX IF NOT EXISTS idx_tools_platform ON tools(platform)",
        "CREATE INDEX IF NOT EXISTS idx_tools_section ON tools(section)",
        "CREATE INDEX IF NOT EXISTS idx_tools_source ON tools(source_repo)",
        "CREATE INDEX IF NOT EXISTS idx_tools_score ON tools(score DESC)",
        "CREATE INDEX IF NOT EXISTS idx_tools_stars ON tools(source_stars DESC)",
        "CREATE INDEX IF NOT EXISTS idx_tools_alive ON tools(alive)",
        "CREATE INDEX IF NOT EXISTS idx_tools_lists ON tools(lists_count DESC)",
        "CREATE INDEX IF NOT EXISTS idx_tools_name ON tools(name_norm)",
        "CREATE INDEX IF NOT EXISTS idx_mentions_repo ON tool_mentions(source_repo)",
        "CREATE INDEX IF NOT EXISTS idx_similarity_clone ON list_similarity(clone)",
    ]
    for stmt in stmts:
        try:
            conn.execute(stmt)
        except Exception:
            pass


def _open_build_conn(data_dir, tmp_path):
    conn = sqlite3.connect(str(tmp_path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    store.migrate(conn)
    store.build_mode(conn)
    return conn


def build(data_dir=None, verbose=True, export=None, export_limit=None,
          index_file=None, readme_dir=None, vacuum=False,
          clone_threshold=None, clone_min_shared=None, clone_min_size=None):
    """Buduje bazę atomowo: zapis do *.db.tmp + os.replace po sukcesie."""
    started = time.perf_counter()
    final_path = store.db_path(data_dir)
    tmp_path = final_path.with_suffix(final_path.suffix + ".tmp")
    try:
        if tmp_path.exists():
            tmp_path.unlink()
    except Exception:
        pass

    conn = _open_build_conn(data_dir, tmp_path)
    try:
        preserved = _preserve_persistent_state(conn, final_path) if final_path.exists() else {}
        carried = preserved.get("carried") or _carry_over(conn)
        copied = preserved.get("copied") or {}
        if copied:
            pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
            if pl:
                _log(verbose, f"  zachowano cache/metadane ze starej bazy: "
                     f"tool_repo_meta={copied.get('tool_repo_meta',0)}, "
                     f"meta={copied.get('meta',0)}, "
                     f"repos={copied.get('repos',0)}, "
                     f"list_fetch_state={copied.get('list_fetch_state',0)}")
            else:
                _log(verbose, f"  preserved cache/metadata from old DB: "
                     f"tool_repo_meta={copied.get('tool_repo_meta',0)}, "
                     f"meta={copied.get('meta',0)}, "
                     f"repos={copied.get('repos',0)}, "
                     f"list_fetch_state={copied.get('list_fetch_state',0)}")
        readme_root = Path(readme_dir) if readme_dir else README_DIR

        _log(verbose, "Synchronizacja list...")
        sync_repos(conn, verbose, index_file=index_file, readme_dir=readme_root)

        phase = time.perf_counter()
        repos = {r["full_name"]: r for r in store.all_repos(conn)}
        with_readme = 0
        raw_mentions = 0
        stats_by_repo = {}
        best = {}
        all_mentions = defaultdict(list)
        junk_count = 0

        for full_name, repo in repos.items():
            readme = readme_root / f"{repo['owner']}__{repo['name']}.md"
            if not readme.exists():
                continue
            try:
                text = readme.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            mentions = parser.parse_readme(text)
            if not mentions:
                stats_by_repo[full_name] = parser.parse_stats([])
                continue
            with_readme += 1
            raw_mentions += len(mentions)
            stats_by_repo[full_name] = parser.parse_stats(mentions)
            repo_stars = int(repo["stars"] or 0)

            for mention in mentions:
                identity = langmap.url_identity(mention["url"])
                junk = langmap.looks_like_junk(
                    mention["name"], mention["url"], mention["description"], identity=identity
                )
                if junk or not identity:
                    junk_count += 1
                    continue
                enriched = dict(mention)
                enriched["url"] = langmap.normalize_url(mention["url"])
                enriched["repo_stars"] = repo_stars
                enriched["repo"] = full_name
                enriched["junk"] = junk
                enriched["repo_language"] = repo["language"] or ""
                enriched["repo_topics"] = repo["topics"] or ""
                all_mentions[identity].append(enriched)
                current = best.get(identity)
                best[identity] = enriched if current is None else _best_mention(current, enriched)

            if verbose and with_readme % 100 == 0 and with_readme:
                pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
                _log(verbose, (f"  sparsowano {with_readme} list, {raw_mentions} wystąpień" if pl else f"  parsed {with_readme} lists, {raw_mentions} mentions"))

        pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
        _log(
            verbose,
            (f"  list z README: {with_readme} | wystąpień: {raw_mentions} | odrzuconych śmieci: {junk_count} | unikalnych narzędzi: {len(best)} | parsowanie: {time.perf_counter() - phase:.1f}s"
             if pl else
             f"  lists with README: {with_readme} | mentions: {raw_mentions} | rejected junk: {junk_count} | unique tools: {len(best)} | parsing: {time.perf_counter() - phase:.1f}s"),
        )

        clone_rows, clone_of = _detect_clones(
            all_mentions, repos, clone_threshold, clone_min_shared, clone_min_size
        )
        if clone_rows:
            summary_clones = clones_mod.summarize(clone_rows)
            pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
            if pl:
                _log(verbose, f"  klony list: {summary_clones['pairs']} par, {summary_clones['clones']} list to kopie ({summary_clones['same_owner']} w ręku tego samego autora)")
            else:
                _log(verbose, f"  list clones: {summary_clones['pairs']} pairs, {summary_clones['clones']} lists are copies ({summary_clones['same_owner']} by the same owner)")

        started_quality = time.perf_counter()
        repo_quality, owner_info = _compute_repo_quality(stats_by_repo, repos, all_mentions, best, carried)
        pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
        _log(verbose, (f"  jakość list: {time.perf_counter() - started_quality:.1f}s" if pl else f"  list quality: {time.perf_counter() - started_quality:.1f}s"))

        repos_with_tools = {m["repo"] for ms in all_mentions.values() for m in ms}
        # rejestr farm SEO (suspected_farms) na podstawie wykrytych ownerów
        try:
            detected = set()
            for owner, oi in owner_info.items():
                if oi.get("farm"):
                    detected.add(owner)
                    sample = ";".join(
                        [fn for fn, r in repos.items()
                         if fn in repos_with_tools
                         and (r.get("owner") or fn.split("/")[0]).lower() == owner][:5]
                    )
                    store.upsert_suspected_farm(
                        conn, owner,
                        repo_count=oi.get("count", 0),
                        median_stars=oi.get("median_stars", 0),
                        sample_repos=sample,
                        status="active",
                        commit=False,
                    )
            # oznacz zniknięte wcześniej aktywne farmy
            try:
                prev_active = store.suspected_farm_owners(conn, active_only=True)
                for owner in prev_active - detected:
                    store.upsert_suspected_farm(conn, owner, repo_count=0, median_stars=0,
                                                sample_repos="", status="vanished", commit=False)
            except Exception:
                pass
            # usuń osierocone wpisy (brak właściciela w aktualnych repos)
            try:
                repo_owners = {
                    (r.get("owner") or fn.split("/")[0]).lower()
                    for fn, r in repos.items()
                    if (r.get("owner") or ("/" in fn))
                }
                if repo_owners:
                    placeholders = ",".join("?" for _ in repo_owners)
                    conn.execute(
                        f"DELETE FROM suspected_farms WHERE lower(owner) NOT IN ({placeholders})",
                        tuple(repo_owners),
                    )
                else:
                    conn.execute("DELETE FROM suspected_farms")
            except Exception:
                pass
            conn.commit()
            if detected:
                pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
                _log(verbose, (f"  suspected_farms: {len(detected)} aktywnych" if pl else f"  suspected_farms: {len(detected)} active"))
        except Exception:
            pass

        tool_meta = store.tool_meta_map(conn)
        if tool_meta:
            pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
            _log(verbose, (f"  metadane narzędzi w bazie: {len(tool_meta)} repozytoriów" if pl else f"  tool metadata in DB: {len(tool_meta)} repos"))
        phase = time.perf_counter()
        rows, mention_rows = _build_tool_rows(
            best, all_mentions, repos, repo_quality, carried, tool_meta, clone_of, owner_info, verbose
        )

        pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
        _log(verbose, (f"  przygotowanie wierszy: {time.perf_counter() - phase:.1f}s" if pl else f"  row preparation: {time.perf_counter() - phase:.1f}s"))

        # masowy zapis: indeksy po załadowaniu danych
        _drop_bulk_indexes(conn)
        now_t = time.perf_counter()
        _write(conn, rows, mention_rows, repo_quality, clone_rows, verbose)
        _create_bulk_indexes(conn)
        conn.commit()
        _log(verbose, f"  zapis do SQLite: {time.perf_counter() - now_t:.1f}s")

        if store.fts_enabled(conn):
            now_t = time.perf_counter()
            conn.execute("INSERT INTO tools_fts(tools_fts) VALUES('rebuild')")
            conn.commit()
            _log(verbose, f"  indeks FTS5 przebudowany ({time.perf_counter() - now_t:.1f}s)")

        _update_repo_stats(conn)
        conn.commit()

        summary = _summary(conn)
        store.set_meta(conn, "last_build", summary["built_at"], commit=False)
        store.set_meta(conn, "last_build_tools", summary["tools"], commit=False)
        store.set_meta(conn, "last_build_mentions", summary["mentions"], commit=False)
        store.set_meta(conn, "clone_pairs", len(clone_rows), commit=False)
        store.set_meta(conn, "clone_lists", len({row["clone"] for row in clone_rows}), commit=False)
        store.set_meta(conn, "lists_without_meta",
                       conn.execute(
                           "SELECT COUNT(*) FROM repos WHERE stars=0 AND language=''"
                       ).fetchone()[0], commit=False)
        store.set_meta(conn, "github_tools_without_own_meta",
                       conn.execute(
                           "SELECT COUNT(*) FROM tools WHERE tool_stars = 0"
                           " AND url_norm LIKE 'github.com/%'"
                       ).fetchone()[0], commit=False)
        summary["seconds"] = round(time.perf_counter() - started, 1)
        store.set_meta(conn, "last_build_seconds", summary["seconds"], commit=False)
        conn.commit()
        store.finish_build(conn, vacuum=vacuum)
        if export:
            path = Path(export)
            if export.endswith(".csv"):
                count = store.export_csv(conn, path, export_limit)
            else:
                count = store.export_json(conn, path, export_limit)
            pl = os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
            _log(verbose, (f"  eksport {path} ({count} pozycji)" if pl else f"  export {path} ({count} items)"))
        conn.close()
        conn = None
        os.replace(tmp_path, final_path)
        return summary
    except Exception:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except Exception:
            pass
        raise
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass


def _detect_clones(all_mentions, repos, threshold=None, min_shared=None, min_size=None):
    """Kopie list + mapa {klon: kanon} (używana przy liczeniu consensusu)."""
    per_list = defaultdict(set)
    for identity, mentions in all_mentions.items():
        for mention in mentions:
            per_list[mention["repo"]].add(identity)
    meta = {
        name: {"stars": repo.get("stars", 0), "quality": repo.get("quality", 0.0)}
        for name, repo in repos.items()
    }
    options = {}
    if threshold is not None:
        options["threshold"] = threshold
    if min_shared is not None:
        options["min_shared"] = min_shared
    if min_size is not None:
        options["min_size"] = min_size
    rows = clones_mod.detect_clones(per_list, meta, **options)
    return rows, clones_mod.clone_map(rows)


def _owner_farm_info(repos, repos_with_tools=None):
    """Wykrywa farmy SEO i masowych agregatorów jednego autora.

    - farma niskogwiazdkowa: >=8 list i mediana gwiazdek <150
    - masowy agregator: bardzo wiele list od jednego ownera (np. uhub/awesome-*),
      przy niskiej/średniej medianie gwiazdek — obniżamy zaufanie i wpływ na consensus.
    Zliczane są tylko repozytoria, które w bieżącym buildzie mają narzędzia (tools > 0).
    """
    allowed = repos_with_tools if repos_with_tools is not None else set(repos.keys())
    by_owner = defaultdict(list)
    for full_name, repo in repos.items():
        if full_name not in allowed:
            continue
        owner = (repo.get("owner") or (full_name.split("/")[0] if "/" in full_name else "")).lower()
        if not owner:
            continue
        by_owner[owner].append(max(0, int(repo.get("stars", 0) or 0)))
    info = {}
    for owner, stars_list in by_owner.items():
        count = len(stars_list)
        vals = sorted(stars_list)
        mid = len(vals) // 2
        median = vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0
        is_farm = count >= 8 and median < 150
        # masowy agregator: dużo podobnych list od jednego autora, ale nie przy
        # wysokiej medianie gwiazdek (wtedy raczej seria wartościowych zasobów)
        is_mass_aggregator = median < 150 and ((count >= 15) or (count >= 10 and median < 250))
        multiplier = 1.0
        if is_farm:
            multiplier = min(multiplier, 0.78)
        if is_mass_aggregator:
            multiplier = min(multiplier, 0.72)
        info[owner] = {
            "count": count,
            "median_stars": median,
            "farm": is_farm or is_mass_aggregator,
            "low_star_farm": is_farm,
            "mass_aggregator": is_mass_aggregator,
            "multiplier": multiplier,
            "aggregator_multiplier": 0.72 if is_mass_aggregator else 1.0,
        }
    return info


def _compute_repo_quality(stats_by_repo, repos, all_mentions, best, carried):
    project_hits = defaultdict(lambda: [0, 0])
    for identity, mention in best.items():
        host = identity.split("/", 1)[0]
        is_project = host in langmap.GIT_HOSTS or langmap.is_package_host(host)
        repo = mention["repo"]
        project_hits[repo][0] += 1
        if is_project:
            project_hits[repo][1] += 1

    alive_by_repo = defaultdict(lambda: [0, 0])
    for identity, mentions in all_mentions.items():
        alive = carried.get(identity, (None, "", ""))[0]
        if alive is None:
            continue
        for mention in mentions:
            alive_by_repo[mention["repo"]][0] += 1
            if alive:
                alive_by_repo[mention["repo"]][1] += 1

    repos_with_tools = {m["repo"] for ms in all_mentions.values() for m in ms}
    owner_info = _owner_farm_info(repos, repos_with_tools=repos_with_tools)

    quality = {}
    for full_name, repo in repos.items():
        stats = dict(stats_by_repo.get(full_name) or {"total": 0})
        stats["pushed_at"] = repo.get("pushed_at")
        stats["list_stars"] = max(0, int(repo.get("stars", 0) or 0))
        checked, ok = alive_by_repo.get(full_name, [0, 0])
        stats["alive_checked"] = checked
        stats["alive_ok"] = ok
        seen, projects = project_hits.get(full_name, [0, 0])
        stats["projects"] = (projects / seen) if seen else None
        owner = (repo.get("owner") or (full_name.split("/")[0] if "/" in full_name else "")).lower()
        oi = owner_info.get(owner) or {}
        if oi.get("farm") or oi.get("low_star_farm"):
            stats["owner_farm"] = True
            stats["owner_farm_multiplier"] = oi.get("multiplier", 0.78)
        if oi.get("mass_aggregator"):
            stats["owner_mass_aggregator"] = True
            stats["owner_aggregator_multiplier"] = oi.get("aggregator_multiplier", 0.72)
        quality[full_name] = scoring.repo_quality(stats)["quality"]
    return quality, owner_info


def _tool_meta_for(identity, tool_meta):
    if not identity or not tool_meta:
        return None

    raw = identity.strip()
    parsed = urlsplit(raw if "://" in raw else f"//{raw}")
    host = (parsed.hostname or "").lower()
    if host != "github.com":
        return None

    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return None
    return tool_meta.get(f"{parts[0]}/{parts[1]}".lower())


def _build_tool_rows(best, all_mentions, repos, repo_quality, carried, tool_meta,
                     clone_of, owner_info, verbose):
    rows = []
    mention_rows = []
    enriched_count = 0
    owner_info = owner_info or {}
    for identity, primary in best.items():
        meta = _tool_meta_for(identity, tool_meta)
        mentions = all_mentions[identity]

        # zbierz unikalne repozytoria (nie-klony) i rozdziel farmy SEO od reszty
        seen_repos = set()
        for mention in mentions:
            repo = mention["repo"]
            if repo in seen_repos or repo in clone_of:
                continue
            seen_repos.add(repo)
        for mention in mentions:
            seen_repos.add(mention["repo"])

        independent = [repo for repo in seen_repos if repo not in clone_of]
        clones_skipped = len(seen_repos) - len(independent)

        farm_repos = []
        non_farm_repos = []
        for repo in independent:
            owner = (repo.split("/")[0] if "/" in repo else "").lower()
            oi = owner_info.get(owner) or {}
            if oi.get("farm"):
                farm_repos.append(repo)
            else:
                non_farm_repos.append(repo)

        # Narzędzia wyłącznie na listach z suspected_farms: brak podbicia consensus/lists_count.
        # Jeśli potwierdzi je wiarygodna lista spoza farmy — liczymy tylko listy spoza farm.
        if non_farm_repos:
            contrib_repos = non_farm_repos
        else:
            contrib_repos = []

        quality_sum = 0.0
        stars_sum = 0
        for repo in contrib_repos:
            q = repo_quality.get(repo, 0.0)
            quality_sum += q
            stars_sum += int(repos.get(repo, {}).get("stars", 0) or 0)

        lists_count = len(contrib_repos)
        owners_count = len({
            repo.split("/")[0].lower() for repo in contrib_repos
        })
        consensus = scoring.consensus(lists_count, owners_count, quality_sum)
        best_quality = max(
            (repo_quality.get(m["repo"], 0.0) for m in mentions), default=0.0
        )

        tool_stars = int(meta.get("stars", 0) or 0) if meta else 0
        tool_forks = int(meta.get("forks", 0) or 0) if meta else 0
        tool_archived = 1 if meta and meta.get("archived") else 0
        if meta:
            enriched_count += 1

        lang = langmap.infer_lang(
            primary["url"],
            primary["name"],
            primary["description"],
            meta.get("language", "") if meta else "",
            primary.get("repo_topics", ""),
            tool_meta=meta,
        )
        platform = langmap.infer_platform(
            primary["url"],
            primary["name"],
            primary["description"],
            primary["section"],
            primary["subsection"],
            primary.get("repo_topics", ""),
        )
        if meta and meta.get("topics"):
            extra = langmap.infer_platform(topics=meta["topics"])
            if extra:
                platform = ";".join(sorted({*platform.split(";"), *extra.split(";")} - {""}))
        domain = langmap.infer_domain(
            primary["section"],
            primary["subsection"],
            meta.get("topics", "") if meta else primary.get("repo_topics", ""),
            primary["description"],
            primary["name"],
        )
        install_method, _ = langmap.install_hint(primary["url"], primary["name"])
        alive = carried.get(identity, (None,))[0]
        alive_reason = carried.get(identity, (None, ""))[1]
        if meta and alive is None:
            alive = 0 if meta.get("status") == 1 else 1
            alive_reason = "not_found" if alive == 0 else "ok"
        first_seen = carried.get(identity, (None, "", ""))[2] or time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
        )

        ctx = {
            "source_stars": primary["repo_stars"],
            "tool_stars": tool_stars,
            "consensus": consensus,
            "list_quality": best_quality,
            "has_desc": langmap.has_description(primary["description"]),
            "alive": alive,
            "source_language": primary.get("repo_language", ""),
            "has_own_meta": bool(meta),
        }
        scored = scoring.tool_score(ctx)

        rows.append(
            (
                primary["name"],
                (primary["name"] or "").lower(),
                primary["url"],
                identity,
                langmap.host_of(primary["url"]),
                primary["description"],
                primary["section"],
                primary["subsection"],
                primary["repo"],
                primary["repo_stars"],
                primary.get("repo_language", ""),
                lang,
                platform,
                domain,
                install_method,
                tool_stars,
                tool_forks,
                tool_archived,
                alive,
                alive_reason,
                lists_count,
                owners_count,
                clones_skipped,
                stars_sum,
                scored["score"],
                scored["underrated"],
                scored["hidden_gem"],
                first_seen,
            )
        )
        for mention in mentions:
            mention_rows.append(
                (
                    identity,
                    mention["repo"],
                    mention["name"],
                    mention["section"],
                    mention["subsection"],
                    langmap.truncate_words(mention["description"], 300),
                )
            )
    _log(
        verbose,
        f"  przygotowano {len(rows)} narzędzi (z metadanymi GitHub: {enriched_count}) "
        f"i {len(mention_rows)} wystąpień",
    )
    return rows, mention_rows


def _write(conn, rows, mention_rows, repo_quality, clone_rows, verbose):
    # Kolejność ma znaczenie dla przeżywalności: _save_clones kończy się
    # własnym commit() (linia niżej). Gdyby stało po DELETE, przerwany build
    # zostawiałby pustą bazę — kasowanie byłoby zapisane, a wstawianie nie.
    # Stąd: wszystko, co commituje, zanim cokolwiek skasujemy.
    _save_clones(conn, clone_rows)
    conn.execute("DELETE FROM tools")
    conn.execute("DELETE FROM tool_mentions")
    conn.executemany(
        "UPDATE repos SET quality=? WHERE full_name=?",
        [(value, full_name) for full_name, value in repo_quality.items()],
    )
    conn.executemany(
        "INSERT OR REPLACE INTO tool_mentions (url_norm, source_repo, name, section,"
        " subsection, description) VALUES (?,?,?,?,?,?)",
        mention_rows,
    )
    insert_sql = (
        "INSERT INTO tools (name, name_norm, url, url_norm, host, description, section,"
        " subsection, source_repo, source_stars, source_language, lang, platform, tags,"
        " install_method, tool_stars, tool_forks, tool_archived, alive, alive_reason,"
        " lists_count, owners_count, clones_skipped, lists_stars, score, underrated,"
        " hidden_gem, first_seen)"
        " VALUES (" + ",".join(["?"] * 28) + ")"
    )
    for chunk_start in range(0, len(rows), 5000):
        conn.executemany(insert_sql, rows[chunk_start:chunk_start + 5000])
    conn.commit()


def _save_clones(conn, clone_rows):
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    conn.execute("DELETE FROM list_similarity")
    conn.execute("UPDATE repos SET clone_of=''")
    conn.executemany(
        "INSERT OR REPLACE INTO list_similarity (canonical, clone, shared, overlap,"
        " clone_size, same_owner, via_chain, computed_at) VALUES (?,?,?,?,?,?,?,?)",
        [
            (row["canonical"], row["clone"], row["shared"], row["overlap"],
             row["clone_size"], 1 if row["same_owner"] else 0,
             1 if row.get("chain") else 0, now)
            for row in clone_rows
        ],
    )
    conn.executemany(
        "UPDATE repos SET clone_of=? WHERE full_name=?",
        [(row["canonical"], row["clone"]) for row in clone_rows],
    )
    conn.commit()


def _update_repo_stats(conn):
    conn.execute(
        "UPDATE repos SET tool_count = COALESCE(("
        "  SELECT COUNT(*) FROM tool_mentions m WHERE m.source_repo = repos.full_name), 0)"
    )
    conn.execute(
        "UPDATE repos SET unique_tool_count = COALESCE(("
        "  SELECT COUNT(DISTINCT m.url_norm) FROM tool_mentions m"
        "  WHERE m.source_repo = repos.full_name), 0)"
    )
    conn.commit()


def _summary(conn):
    tools = conn.execute("SELECT COUNT(*) FROM tools").fetchone()[0]
    lists = conn.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
    mentions = conn.execute("SELECT COUNT(*) FROM tool_mentions").fetchone()[0]
    langs = conn.execute(
        "SELECT COUNT(DISTINCT CASE WHEN lang != '?' THEN lang END) FROM tools"
    ).fetchone()[0]
    with_meta = conn.execute(
        "SELECT COUNT(*) FROM repos WHERE stars > 0"
    ).fetchone()[0]
    return {
        "tools": tools,
        "lists": lists,
        "lists_with_meta": with_meta,
        "mentions": mentions,
        "langs": langs,
        "built_at": time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime()),
    }
