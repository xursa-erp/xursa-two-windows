#!/usr/bin/env bash
# status.sh — facts about the state of an xursa-two-windows window (read-only). Details — status.py.
exec python3 -B "$(cd "$(dirname "$0")" && pwd)/status.py" "$@"
