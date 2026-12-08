---
name: session
description: Starting and saving a session of the spec window or the Coder window. Use at the start of every session and after losing context (before any work), and on the human's words to restore or save the session, or "end of day" (their words are in [words] save / restore of project.config, e.g. "restore session", «восстанови сессию»). State comes from commands, not from memory. The /save-session command starts the "saving" part.
---

# The window's session: start and saving

First read [window] role in project.config and act by your role. Time — only `date` (and the human's time zone).
State comes from commands, not from memory. Do not ask again about what is already decided — it is in the files.

Facts about the window (plugin, config, role, git, deploy mark, the plan's file list) — first
`/xursa-two-windows:status` (`bash ${CLAUDE_PLUGIN_ROOT}/setup/status.sh`); in the answer — as a quote of its output.

## Session start
**Spec window (role = spec):**
1. `pwd` = the window's folder — otherwise the hook and the rules do not apply. The window runs in tmux.
2. Verify the top block of HANDOFF ("▶ START HERE") with commands:
   - project: `git log -5`, `git status`, `git ls-remote origin` (NOT fetch);
   - containers: `docker ps` and start times;
   - the last deploy: sha256 of its files in the container;
   - no temporary stands.
3. Answer: a table "verified / differs" → what is next by HANDOFF.

**Coder window (role = coder):**
1. `pwd` = the project root.
2. Read the top block of the project plan ("SESSION SAVED"; the Coder has no HANDOFF). Verify with commands:
   `git log -5`, `git status`, branch and origin, stands — 0.
3. The plan's file list ([coder] allowed_files): while the spec is open it is needed — leave it.
   The spec is closed (commits made and accepted) but the list remains — say so and delete it.
4. Work — only after restoring. Do not ask again about what is decided.

If the hook stopped the very first action with the reason "project.config", only the human can repair the config —
tell them.

## Saving the session
**Spec window:**
1. State by commands:
   - `git log` and `git status` of the project, `git ls-remote origin`;
   - `docker ps` and start times;
   - stands and temporary files — 0.
2. HANDOFF: a new block at the top, "▶ START HERE" — what is finished, the state, what is next.
   The past goes to archive/HANDOFF-DD-MM.md. The format — setup/templates/HANDOFF.md of the plugin.
3. To the human: after a closed topic — save and restart BOTH windows. A long session eats the usage limit, and
   everything needed is already in files.

**Coder window:**
1. Plan: at the top "SESSION SAVED [date] — production [commit], branch/origin [commit], tree [clean]";
   below — "Finished / Next / Lessons".
2. Commit docs files only (plan, progress), listed explicitly. `git diff --cached --name-only` — no code.
3. commit, then push by [deploy] push in project.config:
   - allow — push yourself → `git ls-remote origin` = HEAD; the push failed — plainly: "the session is not saved";
   - mark — push only with a live deploy mark; no mark — "docs are committed, the human pushes";
   - never — the human pushes; write: "docs are committed, the session will be saved after the human's push".
4. Cleanup: [commands] cleanup — preview only. The list goes to the spec window; after the "go ahead" the human
   runs it with --apply.

## Notes along the way
**Both windows:** a message to the other window starts with a label on the first line — the set of your language
(en: [SPEC], [OK], [PLAN], [QUESTION], [RUN], [DIFF], [DONE], [BLOCKER]; ru: [ТЗ], [ОК], [ПЛАН], [ВОПРОС], [СТЕНД],
[ДИФФ], [ГОТОВО], [БЛОКЕР]; meaning — CLAUDE.md of the window, §5). The result of a step is the done label with
checkable numbers: file, hash, output.
Waiting for the other window's answer — notify_when_idle: true in the same SendMessage, no polling in a loop; an idle
notice is a sign "time to check", not a result.

**Spec window** — only in its own folder:
- a step is closed (spec sent, plan or diff checked, deploy, acceptance, decision) → at once 1–2 lines in HANDOFF,
  time from `date`;
- a "found, not touched" finding (your own or from the Coder's report) → the findings file (FINDINGS.md;
  NAHODKI.md in a Russian setup): date, file:line, the point;
- a new decision of the human → decisions.md lives in the project and the spec window does NOT write it: pass it to
  the Coder as a line for decisions (decision, reason, "Rejected", date and source).

**Coder window:**
- writes decisions.md and the project plan itself (the format — setup/templates/decisions.md and task_plan.md of the
  plugin);
- findings go into the report as a block "Found, not touched: …"; the spec window enters them into the findings file;
- the Coder has no HANDOFF — the state is in the top block of the plan.
