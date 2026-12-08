#!/usr/bin/env bash
# check.sh — a sample check run for todo: stand lock, time limit, raw output. No docker, no network.
#   ./scripts/check.sh [run-name]      (from the project root; the name — lowercase Latin letters, digits, "-")
# While the run is going, the guard.py hook does not let the Coder window change the project: the result of a check
# belongs to the tree it ran on. This script sets and releases the lock itself; in project.config:
# [commands] stand = scripts/check.sh
# The raw output goes to a file OUTSIDE the project: the spec window reads it, not a retelling of the result.
# In the file: the first line — "start: …" (or "NO LOCK: …"), the last — "RESULT: PASS | FAIL | TIME LIMIT, N s".
# With [project] language = ru in project.config the same lines are «начало:», «БЕЗ ЗАМКА:», «ИТОГ: … ПРЕДЕЛ ВРЕМЕНИ».
#   TODO_CHECKS    — reports folder (default ../checks next to the project)
#   TODO_LIMIT_SEC — run limit in seconds (default [stand] timeout_min from project.config, else 1800)
#   TODO_CHECK_CMD — check command (default python3 -B -m unittest -v)
set -uo pipefail

# texts: t "English" "Russian" — by [project] language in project.config (no file or another language — English)
LANGUAGE="$(sed -n 's/^[[:space:]]*language[[:space:]]*=[[:space:]]*\([A-Za-z]*\).*/\1/p' project.config 2>/dev/null | head -1)"
t() { if [ "$LANGUAGE" = ru ]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }

[ -f todo.py ] || { echo "check: $(t "run it from the project root (./scripts/check.sh)" "запускать из корня проекта (./scripts/check.sh)")" >&2; exit 2; }

NAME="${1:-check}"
OUT="${TODO_CHECKS:-../checks}/$NAME"
RAW="$OUT/run.txt"
CMD="${TODO_CHECK_CMD:-python3 -B -m unittest -v}"
RESULT="$(t "RESULT" "ИТОГ")"
SEC="$(t "s" "с")"
mkdir -p "$OUT"
# the raw file is emptied only after the lock is ours (below): a refused run must not wipe a live run's file

# the plugin path is written by the mark.py hook at the window's session start
PLUGIN="$(cat .two-windows/plugin.path 2>/dev/null || true)"
LIMIT="${TODO_LIMIT_SEC:-}"
if [ -n "$PLUGIN" ] && [ -f "$PLUGIN/hooks/lock.py" ]; then
  python3 -B "$PLUGIN/hooks/lock.py" lock "$NAME" $$ \
    || { echo "check: $(t "the stand lock is taken — the run has not started" "замок стенда занят — прогон не начат")" >&2; exit 3; }
  : > "$RAW"
  trap 'python3 -B "$PLUGIN/hooks/lock.py" release $$' EXIT
  [ -n "$LIMIT" ] || LIMIT="$(python3 -B "$PLUGIN/hooks/lock.py" limit 2>/dev/null || true)"
else
  echo "check: $(t "no .two-windows/plugin.path — the run goes WITHOUT the stand lock" "нет .two-windows/plugin.path — прогон БЕЗ замка стенда")" >&2
  echo "$(t "NO LOCK: no .two-windows/plugin.path" "БЕЗ ЗАМКА: нет .two-windows/plugin.path")" > "$RAW"
fi
case "$LIMIT" in ''|*[!0-9]*) LIMIT=1800 ;; esac

START="$(date +%s)"
NOW="$(date '+%Y-%m-%d %H:%M:%S')"
HEAD="$(git rev-parse --short HEAD 2>/dev/null || t "not git" "не git")"
CHANGED="$(git status --porcelain --untracked-files=no 2>/dev/null | wc -l | tr -d ' ')"
{
  echo "$(t "start: $NOW, run $NAME, limit $LIMIT s" "начало: $NOW, прогон $NAME, предел $LIMIT с")"
  echo "$(t "tree: $HEAD, changed files: $CHANGED" "дерево: $HEAD, изменённых файлов: $CHANGED")"
} >> "$RAW"

# watchdog: the check runs in the background; the limit is over — stop it and write that into RESULT.
# Only the check command itself is stopped: processes it started on its own may stay — not tested.
bash -c "$CMD" >> "$RAW" 2>&1 &
JOB=$!
while kill -0 "$JOB" 2>/dev/null; do
  if [ $(( $(date +%s) - START )) -ge "$LIMIT" ]; then
    kill "$JOB" 2>/dev/null; sleep 1; kill -9 "$JOB" 2>/dev/null
    wait "$JOB" 2>/dev/null
    echo "$RESULT: $(t "TIME LIMIT" "ПРЕДЕЛ ВРЕМЕНИ"), $(( $(date +%s) - START )) $SEC" >> "$RAW"
    tail -3 "$RAW"; echo "$(t "raw output" "сырой вывод"): $RAW"
    exit 124
  fi
  sleep 1
done
wait "$JOB"; rc=$?
[ "$rc" -eq 0 ] && verdict=PASS || verdict=FAIL
echo "$RESULT: $verdict, $(( $(date +%s) - START )) $SEC" >> "$RAW"
tail -3 "$RAW"
echo "$(t "raw output" "сырой вывод"): $RAW"
exit "$rc"
