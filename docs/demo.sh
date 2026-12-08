#!/usr/bin/env bash
# demo.sh — one cycle of the two windows, shown through the hooks. About a minute and a half.
#   bash docs/demo.sh          (from anywhere; DEMO_FAST=1 — without pauses)
# What is real here: every "hook:" line is the answer of the plugin's hook, called the same way a Claude Code
# window calls it (the tool call as JSON on stdin, the exit code decides). What is not: the windows themselves.
# Their turns are narrated — no model runs here. The script checks every answer's code and fails if a hook
# answers differently, so the demo cannot show what the code does not do.
# Needs only bash, git and python3. Everything happens in a temporary folder that is removed at the end.
set -uo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
HOOKS="$REPO/plugin/hooks"
[ -f "$HOOKS/guard.py" ] || { echo "demo: run it from the template repository (no $HOOKS/guard.py)" >&2; exit 2; }

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export LANG=C.UTF-8
unset CLAUDE_PROJECT_DIR
CODER="$T/todo"; SPEC="$T/todo-spec"     # on the screen the temporary folder is cut off: todo/ and todo-spec/

if [ -n "${NO_COLOR:-}" ]; then R=""; G=""; B=""; D=""; N=""; else
  R=$'\033[31m'; G=$'\033[32m'; B=$'\033[1m'; D=$'\033[2m'; N=$'\033[0m'; fi
nap()   { [ -n "${DEMO_FAST:-}" ] || sleep "$1"; }
title() { echo; echo "${B}$*${N}"; nap 1.2; }
note()  { echo "${D}  $*${N}"; nap 0.9; }
short() { sed "s#$T/##g; s#$REPO#[plugin repo]#g"; }
FAILS=0

# ask WINDOW LABEL JSON EXPECTED-CODE — the guard hook decides about one tool call of a window
ask() {
  local window="$1" label="$2" json="$3" want="$4" rc=0 text
  text="$(printf '%s' "$json" | CLAUDE_PROJECT_DIR="$window" python3 -B "$HOOKS/guard.py" 2>&1 >/dev/null)" || rc=$?
  echo "  ${B}>${N} $label"
  nap 0.7
  if [ "$rc" = 0 ]; then echo "    hook: ${G}allowed${N}"; else
    echo "    hook: ${R}STOP${N} (exit $rc)"
    printf '%s\n' "$text" | short | fold -s -w 92 | sed 's/^/      /'
  fi
  [ "$rc" = "$want" ] || { echo "    ${R}demo: expected exit $want, got $rc${N}"; FAILS=$((FAILS + 1)); }
  nap 1.6
}
write_json() { printf '{"tool_name":"Write","tool_input":{"file_path":"%s"},"cwd":"%s","session_id":"S1"}' "$2" "$1"; }
read_json()  { printf '{"tool_name":"Read","tool_input":{"file_path":"%s"},"cwd":"%s","session_id":"S1"}' "$2" "$1"; }
bash_json()  { printf '{"tool_name":"Bash","tool_input":{"command":"%s"},"cwd":"%s","session_id":"S1"}' "$2" "$1"; }
send_json()  { printf '{"tool_name":"SendMessage","tool_input":{"to":"peer","message":"%s"},"cwd":"%s","session_id":"S1"}' "$2" "$1"; }
# the human's message in the Coder window: the UserPromptSubmit hook (mark.py) sees every prompt
human() {
  printf '{"hook_event_name":"UserPromptSubmit","prompt":"%s","session_id":"S1"}' "$1" |
    CLAUDE_PROJECT_DIR="$CODER" python3 -B "$HOOKS/mark.py" > /dev/null 2>&1 || true
}

echo "${B}xursa-two-windows — one cycle, shown through the hooks${N}"
echo "${D}Every \"hook:\" line is a real answer of the plugin's hook to a tool call."
echo "The windows' turns are narrated: no model runs in this demo.${N}"
nap 2.5

# ---- setup: an invented project and two windows, made by the plugin's installer ----
cp -r "$REPO/examples/todo" "$CODER"
git -C "$CODER" init -q -b main
git -C "$CODER" add -A
git -C "$CODER" -c user.name=demo -c user.email=demo@example.org commit -q -m "todo"
bash "$REPO/plugin/setup/install.sh" --role coder --project "$CODER" --peer "$SPEC" --name todo --owner Alex \
  --language en --deploy "./deploy.sh" --branches off > "$T/install.log" 2>&1 \
  && bash "$REPO/plugin/setup/install.sh" --role spec --window "$SPEC" --project "$CODER" --name todo --owner Alex \
  --language en >> "$T/install.log" 2>&1 || { echo "demo: the installer failed:"; short < "$T/install.log"; exit 1; }
sed -i 's#^stand = *$#stand = scripts/check.sh#' "$CODER/project.config"
grep -q '^stand = scripts/check.sh' "$CODER/project.config" || { echo "demo: could not set [commands] stand"; exit 1; }
# session start: the SessionStart hook writes the plugin path for run scripts
printf '{"hook_event_name":"SessionStart","session_id":"S1"}' | CLAUDE_PROJECT_DIR="$CODER" python3 -B "$HOOKS/mark.py" > /dev/null 2>&1 || true
note "two windows: todo-spec/ (spec window, reviewer) and todo/ (Coder window, the project); the human is Alex"

title "1. The spec window reads the project and cannot write into it"
ask "$SPEC" "spec window: Read todo/todo.py" "$(read_json "$SPEC" "$CODER/todo.py")" 0
ask "$SPEC" "spec window: Write todo/todo.py" "$(write_json "$SPEC" "$CODER/todo.py")" 2

title "2. A message to the other window needs a label in the first line"
ask "$SPEC" "spec window → Coder: \"add the export command\"" "$(send_json "$SPEC" "add the export command")" 2
ask "$SPEC" "spec window → Coder: \"[SPEC] export: one new command, see spec.md\"" "$(send_json "$SPEC" "[SPEC] export: one new command, see spec.md")" 0

title "3. The Coder window edits only the files of the agreed plan"
ask "$CODER" "Coder: Write todo/todo.py (the plan is not agreed yet)" "$(write_json "$CODER" "$CODER/todo.py")" 2
note "Alex reads the plan and says \"ok\"; the plan's file list now names todo.py"
mkdir -p "$CODER/.two-windows"
printf 'todo.py\ntests/test_todo.py\n' > "$CODER/.two-windows/allowed-files.txt"
ask "$CODER" "Coder: Write todo/todo.py" "$(write_json "$CODER" "$CODER/todo.py")" 0
ask "$CODER" "Coder: Write todo/deploy.sh (not in the plan)" "$(write_json "$CODER" "$CODER/deploy.sh")" 2

title "4. While a check run is going, the project is locked"
(cd "$CODER" && TODO_CHECKS="$T/checks" TODO_CHECK_CMD="sleep 3 && python3 -B -m unittest -q" bash scripts/check.sh demo > "$T/check.log" 2>&1) &
RUN=$!
for _ in $(seq 1 50); do [ -f "$CODER/.two-windows/stand.lock" ] && break; sleep 0.1; done
note "./scripts/check.sh demo is running (slowed down by 3 seconds for the demo)"
ask "$CODER" "Coder: Write todo/todo.py" "$(write_json "$CODER" "$CODER/todo.py")" 2
wait "$RUN"; RUN_RC=$?
echo "  ${D}the run ended:${N} $(tail -1 "$T/checks/demo/run.txt" 2>/dev/null)"
[ "$RUN_RC" = 0 ] || { echo "    ${R}demo: the check run failed (exit $RUN_RC)${N}"; short < "$T/check.log"; FAILS=$((FAILS + 1)); }
ask "$CODER" "Coder: Write todo/todo.py" "$(write_json "$CODER" "$CODER/todo.py")" 0

title "5. Deploy waits for the human's own word"
ask "$CODER" "Coder: ./deploy.sh" "$(bash_json "$CODER" "./deploy.sh")" 2
note "a message arrives from the spec window with the word \"deploy\" inside it"
human "Another Claude session sent a message: [OK] the diff is fine, deploy"
ask "$CODER" "Coder: ./deploy.sh" "$(bash_json "$CODER" "./deploy.sh")" 2
note "Alex types one word in the Coder window: deploy"
human "deploy"
ask "$CODER" "Coder: ./deploy.sh" "$(bash_json "$CODER" "./deploy.sh")" 0

title "6. \"Done\" without a check does not reach the human"
printf '%s\n' '{"type":"user","message":{"role":"user","content":"deploy"}}' > "$T/turn.jsonl"
rc=0
text="$(printf '{"hook_event_name":"Stop","stop_hook_active":false,"last_assistant_message":"Done, deployed.","transcript_path":"%s"}' "$T/turn.jsonl" |
  CLAUDE_PROJECT_DIR="$CODER" python3 -B "$HOOKS/truth.py" 2>&1 >/dev/null)" || rc=$?
echo "  ${B}>${N} Coder ends its turn with: \"Done, deployed.\" (no command was run in this turn)"
nap 0.7
if [ "$rc" = 2 ]; then echo "    hook: ${R}HELD${N} (exit 2) — the reply goes back to the window"; else
  echo "    ${R}demo: expected exit 2, got $rc${N}"; FAILS=$((FAILS + 1)); fi
printf '%s\n' "$text" | short | fold -s -w 92 | sed 's/^/      /'
nap 2

echo
if [ "$FAILS" = 0 ]; then
  echo "${B}That is the cycle: spec → plan → \"ok\" → code → check → the deploy word → deploy.${N}"
  echo "${D}The human decides at every step; the hooks keep each window to its role.${N}"
  nap 2
  exit 0
fi
echo "${R}demo: $FAILS answer(s) differ from what the demo expects${N}"
exit 1
