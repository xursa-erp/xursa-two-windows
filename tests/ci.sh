#!/usr/bin/env bash
# ci.sh — every check of the template in one command (GitHub Actions runs the same).
#   bash tests/ci.sh        (from the template root)
# Only bash, git and the Python standard library. No network, docker or Claude Code needed.
set -euo pipefail
cd "$(dirname "$0")/.."
step() { echo; echo "== $*"; }

step "hooks: guard.py, mark.py, truth.py, lock.py"
python3 -B plugin/hooks/tests/test_guard.py

step "script syntax"
bash -n install.sh
bash -n plugin/setup/install.sh
bash -n plugin/setup/status.sh
bash -n examples/todo/deploy.sh
python3 -B -c "import ast, sys
for f in sys.argv[1:]:
    ast.parse(open(f, encoding='utf-8').read(), f)
print('ast ok:', len(sys.argv) - 1, 'files')" plugin/hooks/guard.py plugin/hooks/mark.py plugin/hooks/truth.py \
  plugin/hooks/words.py plugin/hooks/lock.py plugin/hooks/messages.py plugin/hooks/messages_ru.py \
  plugin/setup/status.py examples/todo/todo.py \
  examples/fastapi-docker/app/main.py examples/fastapi-docker/tests/test_api.py
bash -n examples/todo/scripts/check.sh
bash -n examples/fastapi-docker/scripts/check.sh
bash -n docs/demo.sh
python3 -B -c "import json, sys
for f in sys.argv[1:]:
    json.load(open(f, encoding='utf-8'))
print('json ok:', len(sys.argv) - 1, 'files')" plugin/.claude-plugin/plugin.json plugin/hooks/hooks.json .claude-plugin/marketplace.json

step "sample project examples/todo"
(cd examples/todo && python3 -B -m unittest -q)

step "install.sh + guard.py on the created configs"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/todo/src"
./install.sh --role coder --project "$T/todo" --peer "$T/todo-tz" --owner Test \
  --test "python3 -B -m unittest -q" --deploy "./deploy.sh" > /dev/null
grep -q "^test = python3 -B -m unittest -q" "$T/todo/project.config" && grep -q "^deploy = ./deploy.sh" "$T/todo/project.config" \
  && echo "  ok   options --test/--deploy in the config" || { echo "  FAIL options --test/--deploy"; exit 1; }
./install.sh --role spec --window "$T/todo-tz" --project "$T/todo" --owner Test --language ru > /dev/null
fails=0
probe() {  # window, tool, path, expected code
  local rc=0
  printf '{"tool_name":"%s","tool_input":{"file_path":"%s"},"cwd":"%s"}' "$2" "$3" "$1" |
    CLAUDE_PROJECT_DIR="$1" python3 -B plugin/hooks/guard.py 2>/dev/null || rc=$?
  if [ "$rc" = "$4" ]; then echo "  ok   $2 ${3#$T/} → $rc"; else echo "  FAIL $2 ${3#$T/} → $rc (expected $4)"; fails=$((fails + 1)); fi
}
probe "$T/todo" Write "$T/todo/task_plan.md" 0
probe "$T/todo" Write "$T/todo/src/app.py" 2
probe "$T/todo" Write "$T/todo/project.config" 2
probe "$T/todo-tz" Write "$T/todo-tz/HANDOFF.md" 0
probe "$T/todo-tz" Write "$T/todo/task_plan.md" 2
probe "$T/todo-tz" Read "$T/todo/task_plan.md" 0
[ "$fails" = 0 ] || { echo "install + guard: FAIL = $fails"; exit 1; }

echo
echo "CI: PASS"
