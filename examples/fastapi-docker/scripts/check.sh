#!/usr/bin/env bash
# check.sh — a sample check run with a docker stand: stand lock, time limit, raw output.
#   ./scripts/check.sh [run-name]      (from the project root; the name — lowercase Latin letters, digits, "-")
# The stand is a compose project "verify-[run-name]": it is built, started, checked from inside and removed.
# Nothing is published on the host. While the run is going, the guard.py hook does not let the Coder window change
# the project; if the run dies and its containers remain, the lock stays "in doubt" until the human removes them.
# In project.config:  [commands] stand = scripts/check.sh   and   [stand] containers = verify-{name}-*
# The raw output goes to a file OUTSIDE the project: the spec window reads it, not a retelling of the result.
# In the file: the first line — "start: …" (or "NO LOCK: …"), the last — "RESULT: PASS | FAIL | TIME LIMIT, N s".
# With [project] language = ru in project.config the same lines are «начало:», «БЕЗ ЗАМКА:», «ИТОГ: … ПРЕДЕЛ ВРЕМЕНИ».
#   FD_CHECKS    — reports folder (default ../checks next to the project)
#   FD_LIMIT_SEC — run limit in seconds (default [stand] timeout_min from project.config, else 900)
#   FD_CHECK_CMD — check command (default: compose up --build --wait, then unittest inside the container)
#   FD_KEEP=1    — do not remove the stand at the end (only to see the lock "in doubt"; remove it yourself after)
set -uo pipefail

# texts: t "English" "Russian" — by [project] language in project.config (no file or another language — English)
LANGUAGE="$(sed -n 's/^[[:space:]]*language[[:space:]]*=[[:space:]]*\([A-Za-z]*\).*/\1/p' project.config 2>/dev/null | head -1)"
t() { if [ "$LANGUAGE" = ru ]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }

[ -f compose.yaml ] || { echo "check: $(t "run it from the project root (./scripts/check.sh)" "запускать из корня проекта (./scripts/check.sh)")" >&2; exit 2; }

NAME="${1:-check}"
case "$NAME" in ''|*[!a-z0-9-]*) echo "check: $(t "the run name — lowercase Latin letters, digits and \"-\"" "имя прогона — строчные латинские буквы, цифры и «-»")" >&2; exit 2 ;; esac
STAND="verify-$NAME"
OUT="${FD_CHECKS:-../checks}/$NAME"
RAW="$OUT/run.txt"
CMD="${FD_CHECK_CMD:-docker compose -p $STAND up -d --build --wait && docker compose -p $STAND exec -T api python -m unittest -v tests.test_api}"
RESULT="$(t "RESULT" "ИТОГ")"
SEC="$(t "s" "с")"
mkdir -p "$OUT"
# the raw file is emptied only after the lock is ours (below): a refused run must not wipe a live run's file

# the stand is removed BEFORE the RESULT line is written, so that RESULT stays the last line of the raw file;
# the trap repeats the call only when the script exits some other way
DOWN_DONE=0
stand_down() {
  [ "$DOWN_DONE" = 1 ] && return 0
  DOWN_DONE=1
  [ "${FD_KEEP:-}" = 1 ] && return 0
  docker compose -p "$STAND" down -v --remove-orphans >> "$RAW" 2>&1
}

# the plugin path is written by the mark.py hook at the window's session start
PLUGIN="$(cat .two-windows/plugin.path 2>/dev/null || true)"
LIMIT="${FD_LIMIT_SEC:-}"
if [ -n "$PLUGIN" ] && [ -f "$PLUGIN/hooks/lock.py" ]; then
  # no trap before the lock is ours: a refused second run must not remove the first run's stand
  python3 -B "$PLUGIN/hooks/lock.py" lock "$NAME" $$ \
    || { echo "check: $(t "the stand lock is taken — the run has not started" "замок стенда занят — прогон не начат")" >&2; exit 3; }
  : > "$RAW"
  trap 'stand_down; python3 -B "$PLUGIN/hooks/lock.py" release $$' EXIT
  [ -n "$LIMIT" ] || LIMIT="$(python3 -B "$PLUGIN/hooks/lock.py" limit 2>/dev/null || true)"
else
  echo "check: $(t "no .two-windows/plugin.path — the run goes WITHOUT the stand lock" "нет .two-windows/plugin.path — прогон БЕЗ замка стенда")" >&2
  echo "$(t "NO LOCK: no .two-windows/plugin.path" "БЕЗ ЗАМКА: нет .two-windows/plugin.path")" > "$RAW"
  trap 'stand_down' EXIT
fi
case "$LIMIT" in ''|*[!0-9]*) LIMIT=900 ;; esac

START="$(date +%s)"
NOW="$(date '+%Y-%m-%d %H:%M:%S')"
HEAD="$(git rev-parse --short HEAD 2>/dev/null || t "not git" "не git")"
CHANGED="$(git status --porcelain --untracked-files=no 2>/dev/null | wc -l | tr -d ' ')"
{
  echo "$(t "start: $NOW, run $NAME, limit $LIMIT s, stand $STAND" "начало: $NOW, прогон $NAME, предел $LIMIT с, стенд $STAND")"
  echo "$(t "tree: $HEAD, changed files: $CHANGED" "дерево: $HEAD, изменённых файлов: $CHANGED")"
} >> "$RAW"

# watchdog: the check runs in the background; the limit is over — stop it and write that into RESULT.
# Only the check command itself is stopped; the stand is then removed by stand_down.
bash -c "$CMD" >> "$RAW" 2>&1 &
JOB=$!
while kill -0 "$JOB" 2>/dev/null; do
  if [ $(( $(date +%s) - START )) -ge "$LIMIT" ]; then
    kill "$JOB" 2>/dev/null; sleep 1; kill -9 "$JOB" 2>/dev/null
    wait "$JOB" 2>/dev/null
    stand_down
    echo "$RESULT: $(t "TIME LIMIT" "ПРЕДЕЛ ВРЕМЕНИ"), $(( $(date +%s) - START )) $SEC" >> "$RAW"
    tail -3 "$RAW"; echo "$(t "raw output" "сырой вывод"): $RAW"
    exit 124
  fi
  sleep 1
done
wait "$JOB"; rc=$?
stand_down
[ "$rc" -eq 0 ] && verdict=PASS || verdict=FAIL
echo "$RESULT: $verdict, $(( $(date +%s) - START )) $SEC" >> "$RAW"
tail -3 "$RAW"
echo "$(t "raw output" "сырой вывод"): $RAW"
exit "$rc"
