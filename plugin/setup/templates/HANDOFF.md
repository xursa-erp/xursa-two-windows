# HANDOFF of the spec window — current state only. History: archive/HANDOFF-DD-MM.md
# Rules — CLAUDE.md; findings — FINDINGS.md (read when relevant).
#
# How to keep it:
# - current state only; the whole previous day goes to archive/HANDOFF-DD-MM.md;
# - a step is closed (spec sent, plan or diff checked, deploy, acceptance, decision) → at once a line at the top,
#   1–2 lines;
# - every "ok" of the spec window and every decision of the human — a line with the time; time only from `date`;
# - "verified by me" and "according to the Coder" — apart.

## [DD.MM HH:MM] — [a short line about the closed step]

## ▶ START HERE — saved [DD.MM HH:MM] (re-verified with commands)
STATE: production = [commit] (deployed [when], health [ok]); main = origin = [commit], tree clean;
stands 0; disk [%]; backup [file].
FINISHED [DD.MM]:
- [topic]: [what], [verified by me / according to the Coder]. [NOT ACCEPTED / ACCEPTED live].
▶ NEXT:
0. Verification (skill session, "Session start").
1. …
2. …
Found by the Coder, not touched: … (→ FINDINGS)

## How to start the windows
- Spec window: `tmux new -A -s [spec window folder name] -c [spec window folder] claude`
- Coder window: `tmux new -A -s [project folder name] -c [project folder] claude`
- The tmux session name = the window's folder name, unique on the computer: `-A` attaches to an ALREADY existing
  session with the same name — with short names like "spec" you can land in someone else's window. The plugin —
  `--scope local` in the window's folder (or `claude --plugin-dir [path]/plugin`).
- The windows talk through SendMessage. The recipient is the window whose folder = [window] peer:
  `tmux display -p -t %N '#{pane_current_path}'` (%N — from the ListAgents row); without tmux — the session name =
  the peer folder's name + "-" + a suffix, exactly one. No match — write to nobody; ask the human.

## Postponed
- [what] — [why it is postponed, until which condition].

## Pitfalls
- [a short lesson that kept repeating].
