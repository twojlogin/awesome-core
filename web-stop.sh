#!/usr/bin/env bash
set -euo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$BASE/data/web.pid"

if [ ! -f "$PID_FILE" ]; then
  echo "Nie ma PID file ($PID_FILE). Web UI wygląda na zatrzymane."
  exit 0
fi

PID="$(cat "$PID_FILE" 2>/dev/null || true)"
if [ -z "${PID:-}" ]; then
  rm -f "$PID_FILE"
  echo "Pusty PID file — usunięty."
  exit 0
fi

if ! kill -0 "$PID" 2>/dev/null; then
  rm -f "$PID_FILE"
  echo "Proces $PID już nie działa. Usunąłem stary PID file."
  exit 0
fi

if [ -r "/proc/$PID/cmdline" ]; then
  CMDLINE="$(tr '\0' ' ' < "/proc/$PID/cmdline" 2>/dev/null || true)"
  case "$CMDLINE" in
    *awesome*web*|*web/app.py*) ;;
    *)
      rm -f "$PID_FILE"
      echo "PID $PID nie wygląda na awesome-core web. Usunąłem stary PID file."
      exit 1
      ;;
  esac
fi

echo "Zatrzymuję web UI (PID $PID)..."
kill "$PID" 2>/dev/null || true

for _ in $(seq 1 20); do
  if ! kill -0 "$PID" 2>/dev/null; then
    rm -f "$PID_FILE"
    echo "Zatrzymane."
    exit 0
  fi
  sleep 0.2
done

echo "Proces nie zatrzymał się grzecznie, wysyłam SIGKILL..."
kill -9 "$PID" 2>/dev/null || true
rm -f "$PID_FILE"
echo "Zatrzymane (SIGKILL)."
