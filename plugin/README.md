# xursa-two-windows — two Claude Code windows, a human steers

Русская версия: [README.ru.md](README.ru.md)

Two Claude Code windows: one writes the spec and checks, the other codes. You decide. Hooks stop the common
mistakes before they reach production.

The plugin splits work with AI into two Claude Code windows with different roles. The Coder window writes code by
the spec and the plan. The spec window (reviewer) writes no code: it finds the cause, writes the spec, checks the
plan, the diff and the deploy. The human makes the decisions: an "ok" for the plan and a separate word for the
deploy. There are exactly two windows — not a swarm of agents.

## What the human gets

- Mistakes are caught before the commit: an edit beyond the task, "done" without proof, a broken neighbouring section.
- Deploy, rollback and push do not happen without the human's word — a hook watches this.
- An unverified claim about state does not reach the human: an answer is built as "Checked myself / Not checked".
- Setup for a project is one file, `project.config`; the human's words ("ok", the deploy word) are set in their
  language. The hooks' messages are in English or Russian.

## First run

1. Install the plugin into the window's folder — at the level of this folder only:

   ```
   claude plugin marketplace add https://github.com/xursa-erp/xursa-two-windows --scope local
   claude plugin install xursa-two-windows@xursa --scope local
   ```

2. Start `claude` in this folder and run `/xursa-two-windows:start`: the window asks its questions step by step
   and creates its files.
3. Repeat for the second window in its own folder. To check the state — `/xursa-two-windows:status`.

You need: Claude Code, Python 3.8 or newer, bash; tmux is recommended.

## What is inside

- Commands: `start`, `status`, `spec`, `review-diff`, `deploy-check`, `save-session`, `unlock`.
- Skills: setting up a window, writing a spec, checking a diff, keeping a session.
- Hooks: the guard of boundaries and deploy (`hooks/guard.py`), the marks for the human's words (`hooks/mark.py`),
  the check of claims before an answer (`hooks/truth.py`), the stand lock (`hooks/lock.py`).
- The installer and the templates of a window's files: `setup/` (English; Russian in the `ru` folders).

## What the plugin does not do

- The hooks protect against mistakes, not against a break-in. They do not replace the reviewer's check of the diff
  or the human's decision.
- Do not install it at user level: without `project.config` the hook stops work in every project.
- The hooks load in Claude Code; in the ordinary Claude chat only the skills and commands work.
- The stand lock is not tested on macOS or with a real docker.
- The plugin does not go to the network and collects no data.

## Documentation and license

The full description, a cycle example and the list of an AI coder's common mistakes are in the repository:
https://github.com/xursa-erp/xursa-two-windows.

Author — XURSA. License — MIT (see [LICENSE](LICENSE)).
XURSA is a trademark. The MIT license covers the template code, not the XURSA name or logo.
