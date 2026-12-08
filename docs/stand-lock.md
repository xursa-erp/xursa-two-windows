# Stand lock

Русская версия: [ru/stand-lock.md](ru/stand-lock.md)

Where the rule comes from: the Coder edited files while a check run was going. The result of the check no longer
belonged to that tree, and everything had to be run again. The lock makes this impossible by mistake.

## The rule

While a check run is going, the Coder window does not change the project:

| Not allowed | Allowed |
|---|---|
| Write, Edit on project files | files from `[coder] always` (the plan journal, drafts) |
| writes from Bash: `>`, `sed -i`, `cp`, `mv`, `rm` … | everything outside the project: the check reports folder, temporary files |
| git that changes files: `checkout`, `switch`, `merge`, `reset`, `stash`, `apply`, `pull` … | reading, `git status`, `git add`, `git commit` |
| deploy (even with the mark) | — |

There is one lock for all runs: a second run does not start while the first is alive. The spec window needs no
lock — it does not write to the project.

## How to connect your own run script

1. Name the script in the Coder window's `project.config`:

   ```
   [commands]
   stand = scripts/check.sh          # or a list in [stand] scripts

   [stand]
   containers = verify-{name}-*      # optional: names of the stand's containers; empty — docker is not asked
   ```

2. Set the lock at the start of the script and release it at the end:

   ```
   PLUGIN="$(cat .two-windows/plugin.path)"          # the hook writes the plugin path at the window's session start
   python3 -B "$PLUGIN/hooks/lock.py" lock "$NAME" $$ || exit 3
   trap 'python3 -B "$PLUGIN/hooks/lock.py" release $$' EXIT
   ```

   The run name — lowercase Latin letters, digits and "-". A ready example — `examples/todo/scripts/check.sh`.

Only the run script itself sets and releases the lock: `lock.py` checks that the given PID is its ancestor and that
it is the process of a script from the list. The hook forbids these calls to the window.

## States

| State | What it means | Writing to the project |
|---|---|---|
| none | no lock file | allowed |
| alive | the run process is alive and its start time matches the lock file | stop: "run [name] (PID, since [time]) is in progress" |
| dead | the process is gone (or the PID is taken by another process) and there are no stand containers | allowed: the hook removes the lock file itself, a line goes to `.two-windows/guard.log` |
| doubt | cannot be checked: the lock file is broken; the process is gone but containers remain; docker did not answer | stop with the [BLOCKER] label until the human releases it |

The lock file is `.two-windows/stand.lock` (mode 600, created atomically): `pid`, `start` (the process start time —
protection against PID reuse), `name`, `date`, `cmd`.

## If the lock is stuck

`/unlock` in the Coder window shows the state and the reason. Only the human releases the lock — with the line
from the output:

```
! python3 [plugin]/hooks/lock.py unlock
```

`[plugin]` is the plugin's folder: `/unlock` prints this line with the real path; the path is also in
`.two-windows/plugin.path` and in the hook message "loaded from the folder …".

This line does not release a live run or a lock with containers left: first stop the run or remove the containers.
There is no "force" option, on purpose.

## What the lock does not do

- A run started not through a script from the list does not set the lock.
- The lock protects against an accidental edit, not against intent: the hook does not check the human's commands
  through `!`.
- Without `/proc` (macOS) the start time is taken from `ps`; if that fails too — the state is doubt.
  This branch is written but not tested on macOS.
- With a real docker the lock was tried once — on Linux, on the example `examples/fastapi-docker`, with the hook
  called by a script (the same call a window makes), not from a live window. What the run showed: while the run
  is going — alive, a write to the project is stopped; a second run is refused; after the run — none; the run is
  killed and its container remains — doubt, the write is stopped with [BLOCKER] and `unlock` refuses; the
  container is removed — dead, and the hook removes the lock file at the next write. Not tried with a real
  docker: the case "docker did not answer" (the tests substitute the command).
- The lock does not release on a time limit: a run longer than `[stand] timeout_min` stays alive while its process
  lives. The run script itself stops a hung check ([idle-and-timeouts.md](idle-and-timeouts.md)).
