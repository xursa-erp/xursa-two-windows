# An idle window and timeouts

Русская версия: [ru/idle-and-timeouts.md](ru/idle-and-timeouts.md)

Where the rule comes from: a check run hung for two hours and nobody noticed — the spec window was waiting for a
message, the Coder was waiting for the run.

## Wait, do not poll

- When sending "go ahead" for a run (`[RUN]`) or a task after which an answer is expected, the window sets
  `notify_when_idle: true` in the same SendMessage. ONE notice comes when the other window finishes its turn or exits.
- Do not poll the other window in a loop and do not send "are you done?". A subscription without text is fine: the
  hook lets through a message without text that has `notify_when_idle: true`; it costs the other window nothing.
- An idle notice is not a message from the human and not a result of the work. It is a sign that it is time to check.
  The result comes only from the raw output file.

## The run limit

- The limit = the usual time of this run × 2, but not more than `[stand] timeout_min` from `project.config`
  (30 by default). The usual time comes from earlier raw files: the line "start: …" at the top and
  "RESULT: …, N s" at the end.
- The run script watches the limit itself: when it is over, the script stops the check and writes
  `RESULT: TIME LIMIT`. An example — `examples/todo/scripts/check.sh`. The script takes the limit in seconds from
  the plugin: `lock.py limit`.
  The lines of the raw file are in the language of `[project] language`: `start:`, `RESULT:`, `NO LOCK:`,
  `TIME LIMIT`; with `ru` — «начало:», «ИТОГ:», «БЕЗ ЗАМКА:», «ПРЕДЕЛ ВРЕМЕНИ».
- The sample script stops only the check command itself. Processes that the command started on its own may stay:
  this is not tested. For your own run — stop the whole process group (for example `setsid` and `kill` on the
  group) and check that nothing is left.
- The spec window watches for: "the RESULT line appeared in the raw file" or "the limit is over". The watching
  step — not more often than once a minute.
- An idle notice came but there is no RESULT in the raw file — at once the tail of the raw file and the list of the
  run's processes: the window stopped while the run goes on, or the other way round. Tell the human and the Coder
  where it stopped.
- The limit is over — the same: the tail and the processes, then `[BLOCKER]` to the human with the place where it
  stopped. Do not wait in silence.
- `/status` and `/unlock` in the Coder window show "running N min, limit M min" and "LIMIT EXCEEDED". The stand
  lock is not released by exceeding the limit: while the run process is alive, the project must not be changed.

## When the other window is silent

- A message stays unread longer than usual — do not send it again; check whether the session is alive (the window
  list, ListAgents).
- The window is closed or crashed — tell the human: what was sent, what is awaited, the command to restart the window.
- Do not do the other window's work for it: that is the boundary of the roles. Wait for the human.

## Example (an invented project)

```
[RUN] Go ahead: ./scripts/check.sh export-a. (notify_when_idle: true; usual time 6 min, limit 12 min)
— 12 minutes later there is no RESULT line; the tail of the raw file: "test_export: waiting for the server…" for 9 minutes; the process is alive.
[BLOCKER] Run export-a hangs on test_export (waiting for the server for 9 min), the Coder is idle. Decision needed: stop the run.
```
