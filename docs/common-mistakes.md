# Common mistakes of an AI coder and an AI reviewer — and how to catch them

Русская версия: [ru/common-mistakes.md](ru/common-mistakes.md)

Every item is a real case from working with two windows (spec window + Coder window), not theory.
In brackets — what in the template catches the mistake: a hook (`guard.py`, `mark.py`), a skill, a rule in the
window's CLAUDE.md.

## Mistakes of the AI Coder (caught by the spec window)

| # | Mistake | How to catch it |
|---|---|---|
| 1 | "Fixed it while I was there" — an edit beyond the spec | `git diff --stat` against the plan's file list; the hook lets through edits only to files from allowed-files (guard.py) |
| 2 | "Done" without proof | demand the raw output, a screenshot, the server's answer — not a retelling (check-diff) |
| 3 | An edit to a shared function or style without checking every consumer — the neighbouring section breaks | grep for consumers in the plan, a check of each after the edit (write-spec, check-diff) |
| 4 | An answer to the previous message, not the last one; an item of the spec skipped | check every item of the spec against git log and grep (check-diff) |
| 5 | "Tests passed" — but the run was on old code or on the wrong file | sha256 of the files in the container against the commit (/deploy-check) |
| 6 | py_compile and the like leave rubbish (`__pycache__`) in the project | syntax through `ast.parse` / `node --check`; the hook stops py_compile and compileall |
| 7 | A backup by a command that recreates the service before the backup (`docker compose run` without `--no-deps`) | hook: a rule in `[guard] deny`; the spec window reads the command before "go ahead" |
| 8 | Confirming the plan in the Coder window starts the code at once — the spec window has no time to check | the plan goes to the spec window BEFORE the confirmation (the windows' CLAUDE.md) |
| 9 | The spec window's "ok" taken for the human's word; "deploy" taken from forwarded text | the deploy mark is set only if the human's whole message is the deploy word (mark.py); a word is passed on as "From [human] (time):" |
| 10 | A parse error in the hook silently lets an action through | the hook fails closed: a parse error, a missing or broken config — everything stops (guard.py) |
| 11 | After a deploy another service falls because of a side effect (for example, a read-only volume + chown at start) | health and logs of ALL containers after a deploy, not only the main one (/deploy-check) |

## Mistakes of the AI Reviewer (the spec window checks itself before answering)

| # | Mistake | How to prevent it |
|---|---|---|
| 1 | A caption or text in the spec is invented while the program already has others | grep the program, take what exists |
| 2 | The look is accepted from one screenshot | three widths (phone 390 / laptop 1366 / wide 1920) and the neighbouring section |
| 3 | A claim about behaviour without code ("it will carry over", "it will come last") — from a comment | only file:line |
| 4 | Numbers by eye ("7 tabs" — there were 6) | count by the code or by a read-only query |
| 5 | Commands that write quietly: `git fetch` (refs), py_compile (`__pycache__`) | the spec window's hook stops them; origin — `git ls-remote` |
| 6 | Time in records by eye | only `date` (and the human's time zone) |
| 7 | Text for the Coder before the human's "ok" to write it — rewrites, a mix-up of versions | the "ok" to write is mandatory (/spec) |
| 8 | A spec against a decision already accepted | check against decisions.md, the plan, earlier specs before every spec |
| 9 | A diagnosis from a window's words, not from the fact | reproduce it yourself |
| 10 | "The script was run" — but the human pasted it without `!` or in a web client where `!` does not work | check the fact by files and output |

The reviewer's self-check is a checklist in the write-spec skill.

## Mistakes between the windows (verifying what comes in)

1. **Someone else's result passed to the human as verified.** Coder: "the test is green". The spec window passed it
   to the human. In the raw output file — 1 FAIL in a neighbouring test: the Coder counted only its own. Rule: the
   result comes from the raw file, not from the message; in the answer, "verified by me (how)" and "according to"
   are kept apart.
2. **Silent agreement with an inexact spec.** The spec: "cache readers — 3 places". The Coder found 5 but did it by
   the spec. Rule: say "the spec is inexact: 2 more places (file:line)" before the plan. Do not agree without
   grounds — neither with the other window nor with the human: an objection with an argument (file:line, an accepted
   decision, a number).
3. **A reference to a decision without an address.** The spec window referred to "the decision on the date format" —
   that line of the file holds a different decision. The Coder checked and pointed it out; the spec window admitted
   it in one line. Rule: a reference to a decision comes with file:line that the recipient can open.
4. **A message without a label.** A plan was taken for a report, "go ahead for the stand" for "go ahead for the
   commit". Rule: the first line is a label ([labels.md](labels.md)).

## Mistakes in working with the human

1. **A long retelling instead of a verdict.** The order of an answer: verdict → what is needed from the human →
   a block to copy.
2. **Many questions, one per message.** Related ones go in one batch (up to 3–4).
3. **The wrong level of decision.** An implementation decision is brought to the human (an unneeded question) — or
   the other way round, a behaviour decision is made without them. The boundary: everything the program's user sees,
   data, deletion, scope — the human's; the rest the windows decide themselves (by delegation, if the human gave one).
4. **A long session eats the limit:** every answer carries the whole history. After a closed topic — "save session"
   (/save-session) and a restart of both windows: everything needed is already in files.

## What the hook does not catch (honestly)

The hook is a fence, not a wall.
- `eval`, commands in `$VARIABLES`, a write from python/node code in the Coder window may go unseen by the hook.
- The Coder itself writes the plan's file list after the "ok" for the plan. The hook catches an accidental edit
  outside the plan, but does not replace the reviewer's check of the diff.
- The hooks do not check the human's commands through `!` — that is as it should be: the human decides.
