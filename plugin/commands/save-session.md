---
description: Save the window's session (spec or Coder) — state into files, so the next session starts without history
---

Follow the session skill (part "Saving the session"). First read [window] role in project.config and act by your role.
Collect the state with commands, not from memory. Time — `date`.

## Spec window (role = spec)
1. **State by commands:**
   - `git log -5` and `git status` of the project, `git ls-remote origin`;
   - `docker ps` and container start times;
   - stands and temporary files — there must be 0.
2. **HANDOFF:** a new block at the top, "▶ START HERE" — what is finished, the state, what is next.
   The past goes to archive/HANDOFF-DD-MM.md.
3. **Tell the human:** after every closed topic — save and restart BOTH windows (it saves the usage limit: history
   is not needed, everything is in files).

## Coder window (role = coder)
1. **Plan:** a block at the top, "SESSION SAVED [date]" — production, branch and origin, tree, finished, next, lessons.
2. **Commit — docs files only** (plan, progress), listed explicitly.
   `git diff --cached --name-only` — no code. Code is committed only on "ok" for a diff.
3. **commit, then push by [deploy] push** (project.config):
   - allow — push yourself → `git ls-remote origin` = HEAD; it failed — say it plainly: "the session is not saved";
   - mark — push only with a live deploy mark, otherwise "docs are committed, the human pushes";
   - never — "docs are committed, the session will be saved after the human's push".
4. **Cleanup:** [commands] cleanup — preview mode only. The list goes to the spec window; after the "go ahead" the
   human runs it with --apply.

Answer in the §0 form: what is saved (checked myself: git log / ls-remote / file), what stays open, where the next
session starts; what you did not check — say so.
