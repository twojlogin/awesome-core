#!/usr/bin/env bash
# download.sh — nakładka. Cała logika jest w Pythonie (core/fetcher.py),
# bo bash + jq + curl nie działały na Windowsie, a projekt ma tam być używany.
# Zostawiam skrypt, bo "./download.sh" jest w nawyku wielu osób i w kilku
# starych instrukcjach. Jedyne zadanie: zignorować stare argumenty liczbowe
# (topic, per_page, page_start, page_max) i przekazać resztę do Pythona.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARGS=()
for arg in "$@"; do
  case "$arg" in
    ''|*[!0-9]*) ARGS+=("$arg") ;;   # coś znaczącego: topic albo flaga
    *) ;;                          # liczba: stary format, ignorujemy
  esac
done
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "Nie widzę Pythona. Zainstaluj Python 3.8+ i spróbuj ponownie." >&2
  exit 1
fi
exec "$PY" "$HERE/core/fetcher.py" ${ARGS[@]+"${ARGS[@]}"}
