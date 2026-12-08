# xursa-two-windows

[![test](https://github.com/xursa-erp/xursa-two-windows/actions/workflows/test.yml/badge.svg)](https://github.com/xursa-erp/xursa-two-windows/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue)

**A Claude Code plugin for a two-window workflow: one window writes the spec and reviews, the other codes. You
decide. Hooks stop the common mistakes before they reach production.**

Русская версия: [README.ru.md](README.ru.md)

- **Spec window (reviewer)** — reads the code, finds the cause (file:line), agrees it with you, writes the spec,
  checks the Coder's plan and diff, checks the deploy. It does not write project code.
- **Coder window** — writes code only by the spec and the plan, with your "ok". It deploys only on your separate word.

There are exactly two windows, and a human steers them: decisions, merge and deploy are yours. This is not a swarm
of agents and not an autopilot. The roles' rules, skills, commands and guard hooks are packed into one Claude Code
plugin. Setup for a project is one file, `project.config`.

**Install** — into the window's folder only, never at user level (the steps: [Install in 5 minutes](#install-in-5-minutes)):

```bash
claude plugin marketplace add https://github.com/xursa-erp/xursa-two-windows --scope local
claude plugin install xursa-two-windows@xursa --scope local
```

Then start `claude` and type `/xursa-two-windows:start`.

**Use it when** you want:

- a reviewer that cannot edit the code it reviews;
- a coding window that edits only the files of the plan you agreed to;
- a deploy that waits for your own word — not for a word inside a forwarded message;
- a "done" that does not reach you without a check run in the same turn.

It is not an orchestrator and it does not merge or deploy for you — see
[What it does not do](#what-it-does-not-do).

The template was shaped on a live accounting project (about a month in production); every rule in it grew out of
a real mistake.

## Why two windows

One AI that writes the code and checks itself makes the same mistakes over and over. It edits beyond the task,
writes "done" without proof, breaks the neighbouring section, takes forwarded text for your command. A second
window with a different role catches this before the commit and before production. The list of mistakes and what
catches each one: [docs/common-mistakes.md](docs/common-mistakes.md).

How it is built — each line is a hook's check, not a request in a prompt:

- **The window that checks cannot write the code.** The spec window reads the project; a write into it is stopped
  (`guard.py`).
- **The window that writes is held to the agreed plan.** The Coder window edits only the files from the plan's
  list (`.two-windows/allowed-files.txt`) and the few files that are always allowed.
- **Deploy waits for your word.** The deploy mark is set only when your whole message is the deploy word
  (`mark.py`); without a live mark the deploy command is stopped. The window cannot edit the mark, its settings
  or the hook.
- **A message from the other window is not your command.** Your words inside a forwarded message do not set the
  mark, and a message without a label in the first line does not leave the window.
- **A claim without a check is held.** "Done", "deployed", "passed" in a turn where the window ran no check
  is returned to it once (`truth.py`).

What is not here: an orchestrator that decides for you; a window that reviews its own code; a deploy without
your word; a third window.

The price: two windows cost more tokens and more of your attention than one, and every step waits for your "ok".
The hooks protect against mistakes, not against a break-in.

## The scheme

```
                   human (owner)
           decisions, "ok", the deploy word
              │                           │
              ▼                           ▼
   ┌───────────────────┐      ┌───────────────────┐
   │ spec window       │ ───► │ Coder window      │
   │ own folder nearby │ spec │ project folder    │
   │ project: read-only│ ◄─── │ code by the plan  │
   │ HANDOFF, FINDINGS │ plan │ deploy — on word  │
   │                   │ diff │ task_plan         │
   └───────────────────┘      └───────────────────┘
      link — SendMessage; the windows live in tmux
```

The cycle: question → spec → plan → "ok" → code → diff → check → commit → the deploy word → deploy → deploy check.

**Demo (about 50 seconds):** [docs/demo.cast](docs/demo.cast) is a terminal recording — play it with
`asciinema play docs/demo.cast`, or run the same thing yourself: `bash docs/demo.sh` (no Claude Code needed). Every
hook answer in it is real; the windows' turns are narrated, no model runs.

## Install in 5 minutes

You need: Claude Code, Python 3.8+, bash, git, tmux (recommended). The example is an invented project `~/todo`.

1. Open the folder where the window will live (the project folder for the Coder window, a folder next to it for
   the spec window) and connect the plugin **for this folder only**:
   ```bash
   cd ~/todo
   claude plugin marketplace add https://github.com/xursa-erp/xursa-two-windows --scope local
   claude plugin install xursa-two-windows@xursa --scope local
   claude
   ```
   (or without installing, for one session: `claude --plugin-dir [path to this repository]/plugin`; Claude Code
   then shows the plugin as `xursa-two-windows@inline` — the same copy, loaded for the session)
2. The window greets you: "It looks like you are just starting…". Type **`/xursa-two-windows:start`**.
3. The window asks one question at a time: your language (everything after that is in it), how to address you,
   which window this is, the folders, the key words in your language (deploy, ok, go ahead, yes, save and restore
   session), the test and deploy commands. Every item can be skipped.
4. It shows a summary and the install line — run it yourself through `!`, or answer with the one word "yes".
5. It tells you how to restart the window, open the second window (there too: `/xursa-two-windows:start`) and go
   through the first cycle.

> Until the folder is set up, the guard stops every action of the window — that is by design (fail closed).
>
> ⚠ **Do not install the plugin at user level** (`--scope user` is the default of `claude plugin` and `/plugin`).
> The hook fails closed: in any window without `project.config` it stops everything, so it would break every other
> project on the computer. If a window greeted you in a folder that is not meant for two windows:
> `claude plugin uninstall xursa-two-windows@xursa --scope user`, then `--scope local` only where needed.

### By hand

1. **Coder window** — in the project folder:
   ```bash
   ./install.sh --role coder --project ~/todo --peer ~/todo-spec --owner Ann
   ```
2. **Spec window** — in its own folder next to the project (not inside it):
   ```bash
   ./install.sh --role spec --window ~/todo-spec --project ~/todo --owner Ann
   ```
   Add `--language ru` for a Russian setup (the window's rules, starting files and messages in Russian).
3. **Fill in `project.config`** in both folders: `container`, `url`, `[commands]`, `forbid`.
   A window cannot change this file; only you edit it.
4. **Install the plugin into EACH window's folder, `--scope local` only** (as in step 1 above), or start the
   windows with `--plugin-dir`.
5. **Start the windows:**
   ```bash
   tmux new -A -s todo      -c ~/todo      claude
   tmux new -A -s todo-spec -c ~/todo-spec claude
   ```
   > The tmux session name = the window folder's name, and it must be unique on the computer: `-A` attaches to an
   > ALREADY existing session with the same name. With short names like `spec` or `dev` you can land in somebody
   > else's window.
6. **Check the guard:** `python3 plugin/hooks/tests/test_guard.py` → `PASS N/N`.

`install.sh` does not overwrite existing files. If the project already has its own `CLAUDE.md`, it is left
untouched: `CLAUDE.two-windows.md` appears next to it, and you add the line `@CLAUDE.two-windows.md` at the start
of your `CLAUDE.md`. It is worth adding `project.config` and `.two-windows/` to the project's `.gitignore`.

Status of the checks: the plugin and marketplace structure pass `claude plugin validate`; the hooks have their own
tests (`plugin/hooks/tests/test_guard.py`). The full cycle was run live with `--plugin-dir`; installing through the
marketplace was run live once (local scope, from a local folder; `/xursa-two-windows:status` answered in a window
started without `--plugin-dir`). Installing from GitHub was run live once (version 0.1.1, local scope):
`marketplace add` by the address above, `install`, `/xursa-two-windows:start` in English,
`/xursa-two-windows:status` in a window started without `--plugin-dir`, the guard stopped a write into the project,
then `uninstall` and `marketplace remove`.

## Windows — through WSL

The hooks are Python scripts started as `python3`, the installer and the check scripts are bash, the paths are
POSIX (`~`, `/tmp`), and the windows find each other through tmux. So on Windows the way is WSL: install Claude
Code inside the Linux distribution and follow the steps above there, with the project and the window folders
inside the Linux file system.

**What is checked on Windows: nothing.** Neither WSL nor native Windows (PowerShell, Git Bash) has been run.
Everything in this README was run on Linux (Ubuntu); GitHub Actions runs on Ubuntu too. macOS has not been run
either. If you try it, please open an issue with what worked and what did not.

## One full cycle (the todo project)

A real run with timing and the problems it found: [docs/cycle-example.md](docs/cycle-example.md).

The task: "the task list does not show the creation date".

1. **You → spec window:** "the list has no creation date, look into it".
2. **The spec window** reads the code and finds the cause: `templates/list.html:12` — the field is not printed.
   It asks: "format DD.MM or with the time?" You answer: "DD.MM, ok for the spec".
3. **The spec window** runs `/spec`: a check against decisions.md, then the spec, written once. The spec holds: the
   cause, what to change, what not to touch, the consumers, how to check. It goes to the Coder through SendMessage.
4. **The Coder window** sends a plan: files, lines, the check. The plan goes to the spec window first, which checks
   it against the code. Then you give the "ok".
5. **The Coder window** writes the plan's files into `.two-windows/allowed-files.txt`. The hook lets through edits
   only to them. Then — the code, the tests and the diff to the spec window.
6. **The spec window** runs `/review-diff`: the diff line by line, the syntax, `git diff --stat` = the plan's list,
   the raw test output. A verdict to you: "ok for the commit".
7. **You** write one word in the Coder window: `deploy`. The hook sets a mark for 30 minutes.
   The Coder: tests → backup → deploy → check → push.
8. **The spec window** runs `/deploy-check`: the files in the container = the commit, the backup exists, health,
   all containers are alive, the logs are clean. A line in HANDOFF.
9. The topic is closed. In both windows — `/save-session`, then a restart: the history is not needed, everything
   is in files.

## What the hook guards

`guard.py` checks every tool call: Bash, Read, Write, Edit, Grep, Glob and the rest.
When it stops something, it says why and how to do it right.

| | Spec window (`role = spec`) | Coder window (`role = coder`) |
|---|---|---|
| Project | read-only | writes only to files from the plan's list; `always` — always; data, backups, `*.db` — never |
| git | read-only (`log`, `show`, `diff`, `status`, `ls-remote`); `fetch` — stop | `--force`, `reset --hard`, `revert`, `restore`, `clean -f`, `--no-verify` — stop; push — by `[deploy] push` |
| docker | `ps`, `logs`, `inspect`; `exec` — read-only | up, restart, stop — only with the deploy mark; `run`, `rmi`, `prune -a`, `volume rm` — stop |
| Database | only with `PRAGMA query_only=ON` | — |
| Deploy | never | only after your word (a separate message, the same session, `ttl_min`) |
| Both roles | the `lock` and `forbid` boundary, banned names, `ssh`/`scp`/`gh` — stop, own settings and the plugin are not changed, `py_compile` — stop |

A message to the other window (SendMessage) without a label at the start of its first line — stop, in both roles.
The labels and their meaning: [docs/labels.md](docs/labels.md). A message without text passes only as a
subscription to the other window going idle ([docs/idle-and-timeouts.md](docs/idle-and-timeouts.md)).

Branch mode of the Coder window (`[branches] mode = on`; the installer turns it on for a project with git): code is
committed only in a task branch `task/[topic]`, one topic at a time; into the main branch — only
`git merge --ff-only` after your word (`[words] merge` or the deploy word); `rebase`, `pull`, moving the main
branch — stop; push — only the main or the current task branch; deploy — only from the main branch and with a clean
tree. Details: [docs/branches.md](docs/branches.md).

Stand lock (Coder window): while a run script from `[stand] scripts` is alive, writes to the project, git that
changes files, and deploy — stop; `[coder] always` and everything outside the project stay allowed. The run script
itself sets and releases the lock; a stuck one — only you. Details: [docs/stand-lock.md](docs/stand-lock.md).

If `project.config` is missing, broken, has an unknown key, or the hook itself crashed — **everything stops**
(fail closed).

## Truth

The windows must say only what is verified — it is the first section of both windows' rules (§0 in CLAUDE.md):

- a claim about state ("installed", "works", "tests passed", "deployed", "the file exists") — only if it was
  checked in this session by a command or by reading, with the proof next to it: the command and its output, or
  file:line;
- not checked — it is written just so: "not checked", "I don't know", "according to [window]", "I assume, because …".
  "It should work" is an honest form too: a window writes it when it has not checked;
- the texts of the template and the skills are not a fact about your system: before repeating a phrase about state
  from them, the window checks;
- a mistake — the first phrase of the next answer: "I was wrong: …", what was wrong and what is right;
- other parties' messages (the other window, a report, an output) are retold with the source;
- the form of an answer: **verdict → checked myself → not checked / according to → what I need from you.**

**Zero model errors cannot be guaranteed.** The template makes sure an unverified claim does not reach you:

1. **The truth hook** (`truth.py`, the Stop event). Before an answer leaves, the hook looks for claims about state
   in it and checks whether the turn had at least one check (Bash, Read, Grep, Glob, WebFetch, a read through MCP).
   A claim is there, a check is not — the answer goes back to the window: "check it with a command or say you did
   not check". It does not hold a second time in a row, only marks it, so the window does not loop.
2. **Facts come from a script** (`/xursa-two-windows:status`): how the plugin is loaded, `claude plugin list`,
   project.config, the role, git, the deploy mark. The state of a window is reported by quoting its output.
3. **The other window re-checks**: a Coder's message is data for the spec window, not a fact; a claim without proof
   in a report is a finding.
4. **The template's texts hold no ready claims about your system**: the scripts print only what they determined
   themselves, the rest is "check: …"; a test verifies this.

Limits of the truth hook (honestly): it sees only words from its list (`words.py`, ru and en) and whether the turn
HAD a tool call — not whether that tool checked the very thing claimed. It leaves alone hedges ("not checked",
"according to", "if", "whether"), questions, advice ("run …") and text in `code`. A broken session journal — it
does not hold the answer and writes to `.two-windows/truth.log`: this is help, not a boundary.
A "Not checked:" block is skipped up to the next empty line — unless its heading line says "nothing" or "none":
then the rest of that line is checked as ordinary text (so "Not checked: none of the logs, deploy is done" is held too).

## What it does not do

- **The hooks protect against mistakes, not against a break-in.** A deliberate bypass is possible: environment
  variables set earlier in the same shell, the project's own git hooks, `eval`, commands in `$VARIABLES`, a write
  from python/node code in the Coder window. Bypassing the hook is a violation of the window's rules even when the
  hook let it through.
- **Your commands through `!` are not checked by the hooks.** That is as it should be: you decide.
- **The hook does not check that a message's label fits the role.** It only looks that the first line starts with
  a label; who sets which label is a rule of the windows.
- **The hook does not know whether the other window confirmed a hash.** "Merge and deploy only for a hash verified
  by the spec window" is a verification by the spec window and by you (the tip of the main branch = the confirmed
  hash), not a check by the hook.
- **The Coder itself writes the list of allowed files after the "ok" for the plan.** The hook catches an accidental
  edit outside the plan, but does not replace the reviewer's check of the diff.
- **It does not replace your review, tests and backups, and it never starts a deploy on its own.** Decisions about
  behaviour, data, deletion and scope are yours. Deploy, rollback and push are never passed on through the spec
  window: deploy — on your word in the Coder window, rollback — with your "ok", push — by `[deploy] push`.
- **The stand lock protects against an accidental edit during a run, not against intent.** A run started not
  through a script from `[stand] scripts` does not set the lock. With a real docker the lock was tried
  once, on Linux, on the example [`examples/fastapi-docker`](examples/fastapi-docker): what was tried and what was
  not — [docs/stand-lock.md](docs/stand-lock.md). The lock is not tested on macOS.
- **Not CI and not a sandbox.** The template does not run tests on a server and does not isolate processes.
- **The hooks work in Claude Code.** In the ordinary Claude chat only the skills and commands work,
  without the guard.
- **The recipient is found by the window's folder.** A window writes to the other window only if its folder =
  `[window] peer` (`tmux display -p -t %N '#{pane_current_path}'`; the fallback — session name = folder name +
  suffix). If two windows on the computer have the same folder name (say, two `todo` projects in different places),
  the fallback cannot tell them apart — the window asks you.

## What is inside

| Path | What it is |
|---|---|
| `plugin/` | the `xursa-two-windows` plugin: commands, skills, hooks |
| `plugin/commands/` | `/start`, `/status`, `/spec`, `/review-diff`, `/deploy-check`, `/save-session`, `/unlock` — the full form is `/xursa-two-windows:spec` and so on (the short one works if no other command has the same name) |
| `plugin/skills/` | `setup`, `write-spec`, `check-diff`, `session` (starting and saving a session) |
| `plugin/hooks/guard.py` | the guard hook (PreToolUse): the window's boundaries by `project.config` |
| `plugin/hooks/mark.py` | the deploy mark on your word; hints at session start |
| `plugin/hooks/truth.py` | the truth hook (Stop): an unverified claim about state goes back to the window before it reaches you |
| `plugin/hooks/lock.py` | the stand lock: while a check run is going, the Coder window does not change the project; `/unlock` shows the state |
| `plugin/hooks/messages_ru.py` | Russian texts of the hooks; another language — a `messages_[code].py` file next to it |
| `plugin/hooks/tests/test_guard.py` | tests of the hooks (both roles, no dependencies) |
| `plugin/setup/install.sh` (and the short path `install.sh`) | sets up a window's folder; `/xursa-two-windows:start` runs the same script |
| `plugin/setup/project.config.example` | setup for a project: the window's role, paths, the boundary, commands, deploy (Russian: `project.config.ru.example`) |
| `plugin/setup/windows/` | the roles' rules: CLAUDE.md of the spec window and of the Coder window (Russian: `windows/ru/`) |
| `plugin/setup/templates/` | HANDOFF, FINDINGS, decisions, task_plan — structure and rules of keeping them (Russian: `templates/ru/`) |
| `plugin/setup/status.sh` | facts about a window — only what commands determined (`/xursa-two-windows:status`) |
| `examples/todo/` | a sample project for the first cycle; `scripts/check.sh` — a sample check run with the lock and raw output outside the project |
| `docs/` | [labels](docs/labels.md), [branch mode](docs/branches.md), [stand lock](docs/stand-lock.md), [idle and timeouts](docs/idle-and-timeouts.md), [common mistakes](docs/common-mistakes.md), [cycle example](docs/cycle-example.md); Russian — `docs/ru/` |

## Setup: project.config

Every key, with comments: [plugin/setup/project.config.example](plugin/setup/project.config.example). The main ones:

- `[window] role` — `spec` or `coder`; each window's folder has its own file.
- `[project] root` — the project code; `owner` — whose word counts as the human's; `language` — the language of the
  windows' answers and of the hooks' messages (`en`, `ru`; any other code works with your own words in `[words]`,
  the messages are then in English).
- `[boundary] lock`, `read`, `write`, `forbid`, `banned_names` — the window's boundary.
- `[words]` — your key words in your language: `deploy`, `ok`, `allow`, `yes`, `save`, `restore`, `merge`.
- `[deploy] ttl_min`, `push = allow | mark | never`.
- `[branches] mode`, `main`, `prefix` — branch mode; `[stand] scripts`, `containers`, `timeout_min` — the stand lock.
- `[coder] allowed_files`, `always`, `protect` — what the Coder may edit.
- `[guard] deny` — your own prohibitions (a regex over the command).

Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md). What is planned next: [ROADMAP.md](ROADMAP.md).
What the plugin runs, reads and writes on your computer, file by file (it uses no network):
[plugin/README.md](plugin/README.md#what-the-plugin-runs-reads-and-writes). Vulnerabilities: [SECURITY.md](SECURITY.md).

## License and trademark

MIT — see [LICENSE](LICENSE). Changes: [CHANGELOG.md](CHANGELOG.md).

XURSA is a trademark. The MIT license covers the template code, not the XURSA name or logo.
