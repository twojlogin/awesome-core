#!/usr/bin/env bash
set -euo pipefail

BASE="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$BASE/data/web.pid"
LOG_FILE="$BASE/data/web.log"

if [ ! -f "$PID_FILE" ]; then
  echo "Status: zatrzymane (brak $PID_FILE)."
  [ -f "$LOG_FILE" ] && echo "Ostatni log: $LOG_FILE"
  exit 1
fi

PID="$(cat "$PID_FILE" 2>/dev/null || true)"
if [ -z "${PID:-}" ]; then
  echo "Status: zatrzymane (pusty PID file)."
  rm -f "$PID_FILE"
  exit 1
fi

if kill -0 "$PID" 2>/dev/null; then
  echo "Status: DZIAŁA (PID $PID)."
  [ -f "$LOG_FILE" ] && echo "Log: $LOG_FILE"
  # Spróbuj wyciągnąć URL z logu
  if [ -f "$LOG_FILE" ]; then
    URL="$(grep -Eo 'http://localhost:[0-9]+' "$LOG_FILE" | tail -n 1 || true)"
    [ -n "${URL:-}" ] && echo "URL: $URL"
  fi
  exit 0
fi

echo "Status: zatrzymane (stary PID $PID nie żyje)."
rm -f "$PID_FILE"
[ -f "$LOG_FILE" ] && echo "Ostatni log: $LOG_FILE"
exit 1
