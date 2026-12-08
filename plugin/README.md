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
- The stand lock was tried with a real docker once, on Linux; it is not tested on macOS.
- The plugin does not go to the network and sends nothing anywhere — see the next section.

## What the plugin runs, reads and writes

Everything here happens on your computer. No network: the plugin makes no connections.

**Reads**

- **The session transcript.** The claim check (`hooks/truth.py`) reads the session transcript locally to see which
  tools ran after your last message; it keeps only tool names in memory; nothing is stored or sent.
- The hook input that Claude Code gives it: the tool name and its parameters (`guard.py`), the text of your
  message (`mark.py` — compared with your key words), the window's last reply (`truth.py` — searched for a claim
  word). None of this is saved.
- `project.config`; the plan's file list `.two-windows/allowed-files.txt`; a script, a patch or a file given
  with `<` that the window is about to run — the guard reads its text (files under 500 KB) to check it.
- For the stand lock: `/proc/[pid]` of the run script (`stat`, `cmdline`, `cwd`).

**Runs**

- `git`, read-only (`symbolic-ref`, `status --porcelain`, `diff --cached --name-only`, `rev-parse`,
  `for-each-ref`) — in branch mode and in `/xursa-two-windows:status`.
- `ps` — where there is no `/proc`; `docker ps -a` — only if `[stand] containers` is set.
- `claude plugin list` — only in `/xursa-two-windows:status`.
- The installer (`setup/install.sh`) — once, after your "yes" or by your own hand; it also asks `git` which
  branch is the main one.

**Writes** — into the window's folder, in `.two-windows/`:

- `deploy.mark`, `merge.mark`, `setup.mark` — a session id and a time, when your whole message is the deploy
  word, the merge word or the "yes" to installation. They live for minutes.
- `plugin.path` — the path of the plugin, for the run script.
- `stand.lock` — written by your run script through `hooks/lock.py`: the PID, the start time, the run name, the
  date and the script's command line (up to 500 characters). Removed when the run ends.
- `guard.log` — one line when a dead stand lock is removed by the hook or released by you.
- `truth.log` — one line when the claim check could not read the transcript or failed: the error and the one
  claim word it found (for example "Done").

The two logs grow by a line per event, there is no rotation; you can delete them. No text of the conversation,
no commands and no file contents go into them.

**The installer writes**, once, into the window's folder: `project.config`, `CLAUDE.md` (if you already have
one, it is left untouched and `CLAUDE.two-windows.md` is written next to it), and the starting files
(`HANDOFF.md` and `FINDINGS.md`, or `task_plan.md` and `decisions.md`) — only where no such file exists. For a
spec window it creates the window's folder if it is not there. It does not edit `.gitignore`.

**Does not change** Claude Code's permissions or settings. The window's rules between sessions are the visible
files above — `CLAUDE.md` and `project.config` — which you can read, edit and delete.

## Three ways to use it

1. **Set up a window.** In the window's folder: `/xursa-two-windows:start` — answer the questions, say "yes";
   then `/xursa-two-windows:status` shows the facts about the window.
2. **Spec window.** "Why does the export lose the last row? Find the cause" → the window reads the project and
   names file:line; `/xursa-two-windows:spec` writes the spec; after the Coder's work
   `/xursa-two-windows:review-diff` checks the diff against the spec.
3. **Coder window.** Give it the spec; it sends a plan and waits for your "ok"; it edits only the plan's files;
   your separate message `deploy` lets the deploy command through; `/xursa-two-windows:deploy-check` checks the
   result.

## Support

Questions and bugs — the issues of the repository: https://github.com/xursa-erp/xursa-two-windows/issues.
Vulnerabilities — privately, as `SECURITY.md` in the repository says.

## Documentation and license

The full description, a cycle example and the list of an AI coder's common mistakes are in the repository:
https://github.com/xursa-erp/xursa-two-windows.

Author — XURSA. License — MIT (see [LICENSE](LICENSE)).
XURSA is a trademark. The MIT license covers the template code, not the XURSA name or logo.
