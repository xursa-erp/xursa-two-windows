#!/usr/bin/env bash
# deploy.sh — the sample "deploy" of todo: a copy of the code into the production folder. No docker, no network.
# The order, as in the Coder window's rules: tests FAIL=0 → backup of production → copy → VERSION = the commit.
# The guard.py hook lets this script through only after the human's word (the deploy mark).
#   TODO_PROD    — the production folder  (by default ../prod next to the project)
#   TODO_BACKUPS — the backups folder     (by default ../backups)
set -euo pipefail
cd "$(dirname "$0")"

PROD="${TODO_PROD:-../prod}"
BACKUPS="${TODO_BACKUPS:-../backups}"
FILES=(todo.py)

[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "deploy: the tree is not clean — commit first" >&2; exit 1; }

echo "1/4 tests"
python3 -B -m unittest -q || { echo "deploy: tests FAIL — no deploy" >&2; exit 1; }

echo "2/4 backup of production"
mkdir -p "$PROD" "$BACKUPS"
STAMP="$(date +%Y%m%d-%H%M%S)"
tar -czf "$BACKUPS/prod-$STAMP.tar.gz" -C "$PROD" .
ls -l "$BACKUPS/prod-$STAMP.tar.gz"

echo "3/4 copy"
cp "${FILES[@]}" "$PROD/"

echo "4/4 version"
git rev-parse HEAD > "$PROD/VERSION"
python3 "$PROD/todo.py" --health
