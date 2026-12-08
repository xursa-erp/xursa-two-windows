---
name: setup
description: First run of xursa-two-windows — set up the window's folder (spec window or Coder window) with the human, step by step. Use when the human typed /xursa-two-windows:start, writes "I'm just starting", "how do I set this up", "how do I use this" (in any language), or the context holds the [xursa-two-windows] greeting saying the window is not set up yet («ещё не настроен»). A short interview, one question at a time, in the human's language; then installation (after their "yes") and step-by-step instructions.
---

# First run: setting up the window

You are guiding a person who has just downloaded the template. Speak simply, one question at a time, no extra words.
Wherever possible, every question has a "skip" option.

## Important before you start
- **What already exists — by fact only**: `bash ${CLAUDE_PLUGIN_ROOT}/setup/status.sh` (the hook lets it
  through even before setup; it sits next to the installer; if the line still shows the literal text
  `${CLAUDE_PLUGIN_ROOT}`, take the path from the hook message — do not search the disk for the plugin). Speak about the state by quoting its output, not from this skill's text.
- **Until the window is set up, the guard hook stops ALL the window's tools**: reading files, ls, any command.
  This is not an error. Do not try to read or check anything — only ask. The only command the hook lets through is
  the installer, and only after the human's "yes".
- **Take the installer path and the window folder from the hook message**
  `[xursa-two-windows] Installer: … Window folder: …` (it arrives at start and with every message from the human;
  with a Russian locale the same line reads `Установщик: … Папка окна: …`). Never guess the path.
- If the window is already set up (no "is not set up" / «ещё не настроен» message, project.config exists) — say that setup is already
  finished; only the human can change it, by editing project.config in their own editor. Show briefly what is in it.

## Interview (one question at a time)
1. **Language first.** "Which language do you prefer? / На каком языке вам удобнее работать?" — any language.
   From this moment EVERYTHING — questions, summary, instructions — is in the chosen language.
   → `--language [code]`: ru, en, uz, kk … (2–3 Latin letters). The code is written as is — the window answers by
   it later. Do not replace it with en or ru.
2. **Who is in charge.** "How should we address you? Only your word will count as permission for the windows."
   → `--owner`.
3. **Which window this is.** Explain briefly:
   - *spec window (reviewer)* — digs into the task, writes the spec, checks the other window's work; writes no
     project code;
   - *Coder window* — writes code by the spec, only after your "ok"; deploys only on your separate word.
   Ask which of them this window is (the folder from the hook message). → `--role spec` or `--role coder`.
4. **Folders.**
   - Coder: the project folder = this window's folder — confirm. → `--project [window folder]`.
   - Spec: "Where is the project code (full path)?". This window's folder must be NEXT TO the project, not inside
     it. → `--window [window folder] --project [path]`.
5. **The second window** (Coder only): first "Is there already a folder for the spec window? If yes — its full
   path". There is — use that folder. There is not — suggest `[project]-spec` next to the project and say it will
   have to be created. → `--peer`.
   (The window cannot check folders before setup — the guard; trust the human's answer.)
   For the spec window the second window is the project; do not ask.
6. **Key words.** Show the set for the chosen language and ask "keep or change?":
   - ru: deploy — `деплой, ltgkjq`; ok — `ок, ok, jr`; allow — `можно, vj;yj`; yes — `да, lf`;
     save — `сохрани сессию`; restore — `восстанови сессию`;
   - en: deploy — `deploy`; ok — `ok`; allow — `go ahead, allowed`; yes — `yes`; save — `save session`;
     restore — `restore session`;
   - another language — there is no set: ask for all six words (several per word, comma-separated, are fine);
     without any one of them the installer stops and names the missing one.
   Explain: the deploy word works only when it is the whole message; inside a longer text or in a message from the
   other window it does not count. Changed ones → `--word-deploy`, `--word-ok`, `--word-allow`, `--word-yes`,
   `--word-save`, `--word-restore`; the language's set is unchanged — no keys needed.
   Coder window only, if the project is a git repository: ask "Work through task branches? (recommended)".
   Explain in one sentence: code is written in a branch `task/[topic]`, reaches the main branch only by a merge on
   the human's word, and deploy goes only from the main branch. "Yes" or no answer — no key needed (the installer
   turns it on); "no" → `--branches off`. Merge word: ru — `слей`, en — `merge`; a custom one → `--word-merge`
   (optional for another language: without it the merge goes on the deploy word).
7. **Project commands** (may be skipped; later — by hand in project.config):
   - how tests are run → `--test`;
   - how deploy is done → `--deploy` (the hook lets it through only after the deploy word);
   - how to check that everything is alive after a deploy → `--deploy-check`.
   If a command contains `; & | $ ( ) < >` the hook will not let it through in the installer line: skip such a
   command now and put it into project.config later.

## Summary and installation
1. Summary — as a table: language, human, role, folders, second window, words, commands.
2. The installer line — a single line, values with spaces in single quotes:
   `bash [installer path] --role … --project … [--window …] [--peer …] --owner '…' --language … [--word-… '…'] [--test '…'] …`
3. First show how to run it themselves (the "!" way): `! bash [installer path] …` — the human sees what will run.
4. Ask: "Install? Answer with one word: [the "yes" word of the chosen language]". Only the whole message counts as
   permission (the hook sets a mark for 10 minutes).
5. After "yes" — run exactly that line. The hook stopped it — show the reason and offer the "!" way.
6. Show the installer's output: what it created and what it left alone.

## After installation — instructions for the human (in their language)
1. **Restart this window**: the window's rules (CLAUDE.md) are picked up at start. `/exit`, then exactly the command
   from the installer's window-start line (or from the hook message "[xursa-two-windows] … To restart the window: …"
   / «Перезапуск окна: …»).
   A window started with `--plugin-dir` is restarted with it too, until `claude plugin list` shows the plugin for
   this folder: otherwise the window may be left without the guard. If the window is ALREADY started that way (hook
   message "This plugin instance is loaded from the folder …" / «… загружен из папки …»), say exactly that: "the window is started correctly; use the same
   command when restarting" — not "start it with --plugin-dir", as if it were otherwise now.
   The tmux session name is the folder name, unique on the computer: `-A` attaches to an existing session with the
   same name.
   **Window files into git** (Coder window, the project is a git repository): if the installer printed the line
   "the window files are not in git yet … git -C … add … && git -C … commit …" — show that line to the human as
   is, the "!" way. The window does not run it itself: on the main branch CLAUDE.md is committed only by the human.
   Until then `git status` shows these files as untracked — that does not block a task branch (the hook looks at
   tracked files only), but say it in one line.
2. **Plugin**: the window does not know where and how it is set up. The hook only reports where THIS copy was loaded
   from ("[xursa-two-windows] This plugin instance is loaded from …"). The rest must be checked: `claude plugin list`
   (run it and show the output — or ask the human to). By the output:
   - xursa-two-windows is enabled for user — move it: `claude plugin uninstall xursa-two-windows@xursa --scope user`,
     then in the window's folder `claude plugin install xursa-two-windows@xursa --scope local`;
   - it is absent from the list and the window runs on `--plugin-dir` — say so; optionally put it into the window's
     folder only (`--scope local`), the commands are in the installer's output.
   Truth rule: neither "it is enabled for all folders" nor "there is nothing at user level" — without the output of
   `claude plugin list` in this session.
3. **The second window**: open it in its folder the same way as this one (with `--plugin-dir`, if so), and run
   `/xursa-two-windows:start` there too.
4. **The first cycle** (commands may be typed short, `/spec`, or in full, `/xursa-two-windows:spec`):
   1) in the spec window — describe the task in your own words → the window digs in and asks questions;
   2) your "[ok]" to write → `/xursa-two-windows:spec` — the spec goes to the Coder window;
   3) the Coder window sends a plan → the spec window checks it → your "[ok]";
   4) the Coder writes code → the spec window reviews it (`/xursa-two-windows:review-diff`) → your "[ok]" to commit;
   5) in the Coder window — the word "[deploy]" as a separate message → deploy;
   6) the spec window checks the deploy (`/xursa-two-windows:deploy-check`);
   7) the topic is closed → "[save session]" in both windows (`/xursa-two-windows:save-session`) and restart them.
   In square brackets — the words chosen in the interview.
5. **Where things live**: project.config — settings (only the human edits it); spec window — HANDOFF.md (state) and
   the findings file (FINDINGS.md; NAHODKI.md in a Russian setup); Coder window — task_plan.md (plan and state),
   decisions.md (decisions). In the project's .gitignore — `project.config` and `.two-windows/`.
