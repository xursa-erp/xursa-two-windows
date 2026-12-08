# Labels on messages between the windows

Русская версия: [ru/labels.md](ru/labels.md)

The human sees only the first line of a message in the preview. The label shows at once whether a decision is
needed from them, whether an answer is awaited, whether something may be run. Without labels messages get mixed
up: a plan is taken for a report, "go ahead for the stand" for "go ahead for the commit".

## The rule

- The first line of EVERY message between the windows starts with one label. No label — the recipient asks to
  resend it with a label and does not act on the message. The hook stops a SendMessage without a label.
- One label — one meaning. A remark and a permission together — two messages, or the main label and an explicit list.

| Label | Russian set | Who sets it | Meaning |
|---|---|---|---|
| [SPEC] | [ТЗ] | spec window | the full text of the task (only after the human's "ok" to write it) |
| [OK] | [ОК] | spec window | the human's decision in their words (with the time), or the spec window's "ok" by delegation; for a commit — with the hash |
| [PLAN] | [ПЛАН] | both | the Coder sends a plan; the spec window answers on the plan (accepted / remarks) |
| [QUESTION] | [ВОПРОС] | both | an answer is needed; work on the topic stops until it comes |
| [RUN] | [СТЕНД] | spec window | "go ahead" for a check run (the launch line verbatim) |
| [DIFF] | [ДИФФ] | both | Coder: a diff to verify; spec window: remarks on the diff (what to fix) |
| [DONE] | [ГОТОВО] | both | a step is finished, the result with checkable numbers (file, hash, output) |
| [BLOCKER] | [БЛОКЕР] | both | cannot go further without a decision: what is in the way and what is needed |

The hook accepts a label of either set: the windows' rules may be in one language and the answers to the human in
another. Which window sets which label is a rule of the windows; the hook only checks that a label is there.

## The human's word in the other window

- "[OK] From the human (HH:MM): …" — only in their words and only if they directly asked to pass it on or answered
  a question for that window.
- Never your own "ok" in place of the human's. By delegation: "[OK] From the spec window (delegation of DD.MM, HH:MM): …".
- Deploy, rollback and push are never passed on: the human says it themselves in the Coder window.

## Examples (an invented project)

```
[PLAN] Export tasks to CSV: 3 files (todo.py, export.py, tests/test_export.py), one commit; question: separator ; or , ?
[RUN] Go ahead: python3 -m unittest tests/test_export.py. Verified by me: the test reads only a temporary file.
[BLOCKER] The export test fails on an empty list: the function expects at least one task. Decision needed: an empty file or a refusal.
```
