#!/usr/bin/env bash
set -euo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"
cd "$BASE"

PID_FILE="$BASE/data/web.pid"
LOG_FILE="$BASE/data/web.log"
mkdir -p "$BASE/data"

if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    echo "Web UI już działa (PID $PID)."
    echo "Log: $LOG_FILE"
    echo "Status: ./web-status.sh"
    exit 0
  fi
  rm -f "$PID_FILE"
fi

echo "Uruchamiam awesome-core web UI w tle..."
nohup ./awesome web "$@" > "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"

# krótki check, czy nie padło od razu
sleep 1
if kill -0 "$PID" 2>/dev/null; then
  echo "Działa (PID $PID)."
  URL=""
  for _ in 1 2 3 4 5; do
    URL="$(grep -Eo 'http://(localhost|127\\.0\\.0\\.1):[0-9]+' "$LOG_FILE" | tail -n 1 || true)"
    [ -n "${URL:-}" ] && break
    sleep 1
  done
  if [ -n "${URL:-}" ]; then
    echo "URL: $URL"
  else
    echo "URL: sprawdź log (jeszcze się uruchamia): $LOG_FILE"
  fi
  echo "Log: $LOG_FILE"
  echo "Zatrzymaj: ./web-stop.sh"
  echo "Status: ./web-status.sh"
else
  echo "Proces zakończył się od razu. Ostatnie linie logu:"
  tail -n 40 "$LOG_FILE" || true
  rm -f "$PID_FILE"
  exit 1
fi
