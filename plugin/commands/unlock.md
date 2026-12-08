---
description: Stand lock — show its state and the line the human uses to release a stuck lock (the command itself releases nothing)
---

The stand lock keeps the Coder window from changing the project while a check run is going. This command only SHOWS
the state.

1. Run it and show the human the output as is:

   `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/lock.py state`

   The line above already holds the plugin's real path — run it as is. Only if it still shows the literal text
   `${CLAUDE_PLUGIN_ROOT}` (not substituted): take the path from the file `.two-windows/plugin.path` in the Coder
   window's folder or from the hook message `[xursa-two-windows] … loaded from the folder …` (ru: `… загружен из
   папки …`). Do not search the disk for the plugin — the hook will stop it.

2. By state:
   - **none** — there is no lock; if a write is still stopped, the cause is different — read the hook's stop text.
   - **alive** — a run is going. Wait for it to end; it cannot and must not be released.
   - **dead** — the run ended abnormally; the hook will remove the label at the next write. Nothing to do.
   - **doubt** — it cannot be verified (broken label, stand containers left over, docker does not answer). Show the
     human the cause from the output and the line to copy — ONLY they run it:

     `! python3 ${CLAUDE_PLUGIN_ROOT}/hooks/lock.py unlock`

     This line will not release a live run or a lock with containers left over: remove the cause first.

The window never runs `lock.py lock`, `release` or `unlock` itself — the hook will stop it. Do not look for
workarounds and do not edit the label file: this is the human's decision.

Truth rule: speak about the lock only by quoting the output of `lock.py state`.
