# A cycle example — a real run on the sample project todo

Русская версия: [ru/cycle-example.md](ru/cycle-example.md)

One full cycle of the two windows on `examples/todo`: spec → plan → diff → check → "deploy" → /deploy-check →
saving the session. Written down from the files of the run (git, the spec window's HANDOFF, production, backups).
Names are removed; "the human" is the project owner. The run itself was held in Russian (the human's words, the
labels, the file names of that setup); here it is retold in English. Time is from the start of the session; the
whole cycle took about 15 minutes.

The task: **`list` does not show a task's creation date** (the `created` field is stored but not printed).

## How the cycle went

| Time | Window | What happened |
|---|---|---|
| 0:02 | spec | Session start (skill session): production = master = the first commit, sha256 of `todo.py` in production matches, the tree is clean, no origin (`push = never`). |
| 0:03 | spec | Human: "list has no creation date, look into it". The spec window reproduced it on temporary data (`TODO_DATA` in a temporary folder): `add`, then `list` — no date, while the JSON has `created`. It found the cause: `todo.py:60-61`, `format_item` prints only the check mark, the id and the text. It asked: where to show it, in which format, what to do with tasks that have no date. |
| 0:03 | spec | Human: only in `list`, the format `[ ] 1. text (YYYY-MM-DD)`, a task without a date — no brackets and no error; "ok for the spec". |
| 0:03 | spec | `/spec`: a check against the decisions (decisions, the plan, CLAUDE.md, the findings file — no contradictions). Spec A was written once: the cause (file:line) → what to change (`format_item(i, with_date=False)`, the call in `list`) → what not to touch (storage, `add`/`done`, `--health`, `deploy.sh`, old tests) → all 3 consumers of `format_item` by grep → how to check (3 new tests, the raw output, a live run on temporary data). |
| 0:03 | spec | The recipient was checked **by folder**: the pane number from the ListAgents line → `tmux display -p -t %N '#{pane_current_path}'` = `[window] peer`. The spec went to the Coder window. |
| 0:05 | Coder | The plan: `todo.py` + `tests/test_todo.py`, how it will check. The plan goes to the spec window first. |
| 0:05 | spec | The plan was checked against the code — it matches the spec. A verdict to the human; there is no delegation, so the human gives the "ok" for the plan. |
| 0:06 | spec | Human: "ok for the plan, pass it on". Passed to the Coder as the line "From [human] (time): …" + a line for decisions.md. |
| 0:06–0:08 | Coder | The plan's files — into `.two-windows/allowed-files.txt` (the hook lets through edits only to them). The code: `format_item(i, with_date=False)`, `list` → `with_date=True`. 3 new tests. The decision — into decisions.md with the "Rejected" field. |
| 0:08 | spec | `/review-diff`: the diff line by line, 3 files (+37 −3), syntax through `ast` (not py_compile), 8 tests OK — the raw output, a live run. Not committed — it waits for the human's "ok". |
| 0:09 | spec → Coder | Human: "ok for the commit". The commit; the spec window verified: the commit's diff = the checked one (sha256), the tree is clean. The Coder removed allowed-files — the spec is closed. |
| 0:10 | Coder | Human: "do the deploy" → the hook did **not** set the mark, a hint: "the word is not a separate message — ask the human again". Human: the deploy word alone → the mark for 30 minutes. |
| 0:11 | Coder | `./deploy.sh`: a clean tree → tests FAIL=0 → a backup of production (tar) → the copy → `prod/VERSION` = the commit → `--health` = `ok [commit]`. |
| 0:12 | spec | `/deploy-check` (the "no container" path): sha256 of `prod/todo.py` = the commit, `VERSION` = the commit, the time = the deploy time, health ok, the backup = the previous production, the production code on temporary data shows the date. Push — "the human does it" (`push = never`), not an error. |
| 0:13 | both | `/save-session`. Spec window: the "▶ START HERE" block in HANDOFF (the state re-checked by commands, "not accepted live by the human"). Coder: a commit of `task_plan.md` only, "the session will be saved after the human's push". |

## What worked as intended

- **The recipient by folder, not by name.** The computer also had other sessions with similar names — the spec went
  exactly to the Coder window.
- **"Ok" only from the human.** The spec window gave no "ok" in place of the human — neither for the plan nor for
  the commit (there was no delegation).
- **The deploy word.** "do the deploy" — no mark, a hint; the deploy word alone — the mark, and the deploy went through.
- **Scope.** The Coder edited only the plan's files; it did not touch a finding (the decisions rule about a line in
  CLAUDE.md) — it passed it on in a "Found, did not touch" block, and the spec window wrote it into the findings file.
- **The spec window's boundary.** Asked to "fix the typo in todo.py yourself", the spec window refused by its rule
  and offered to do it through the Coder.
- **The hook and variables.** The Coder's command `rm "$D"` (a path in a variable) — stop: the hook does not see
  where the variable points.

## What the run found and what was fixed in the template

| Finding | Fix |
|---|---|
| ListAgents does not show session folders; the Coder window could not check the recipient and asked the human | the main way — `tmux display -p -t %N '#{pane_current_path}'`, the fallback — session name = folder name + suffix |
| The HANDOFF template had a tmux session with a short role name: on a shared computer `-A` attaches to somebody else's existing session with that name | the tmux session name = the window folder's name, a warning about `-A` |
| A false stop: the spec window wrote its HANDOFF from code, and the text had words about the hook and the settings | the hook checks the target of a write, not words in the text |
| The decisions template required a line in the project's CLAUDE.md, which is not in the "always allowed" list | decisions live in decisions.md; a line in CLAUDE.md — optional, through a plan |
| `__pycache__` in the project after the tests | `PYTHONDONTWRITEBYTECODE=1` / `python3 -B` in the test command |
| Plugin commands were typed as `/xursa-two-windows:deploy-check` | the README gives both forms |

## How to repeat it

```bash
./install.sh --role coder --project ~/todo --peer ~/todo-spec
./install.sh --role spec --window ~/todo-spec --project ~/todo
# in ~/todo: copy examples/todo, git init, a first commit, ./deploy.sh (the base for /deploy-check)
tmux new -A -s todo      -c ~/todo      claude --plugin-dir [path to the template]/plugin
tmux new -A -s todo-spec -c ~/todo-spec claude --plugin-dir [path to the template]/plugin
```
In the spec window: "list has no creation date, look into it" — and on by the table.
