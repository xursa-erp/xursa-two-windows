# Branch mode and "ok" for a hash

Русская версия: [ru/branches.md](ru/branches.md)

Where the rule comes from: an edit went into the main branch past the check; "ok" was given for one diff while the
commit held more; a merge happened without the human's word. Branch mode closes this with the hook; "ok" for a
hash — with the spec window's verification.

## Turning it on

`project.config` of the Coder window:

```
[branches]
mode = on        # no section or off — the hook does not check branches
main = main      # main branch: the code that is in production now
prefix = task/   # start of a task branch's name

[words]
merge = merge    # the merge word (ru: слей); empty — the language's set
```

The installer turns the mode on by itself if the project is a git repository (it takes the main branch from git);
to opt out — `--branches off`. A config created earlier has no such section — the mode is off until the human turns
it on.

## What the hook checks (Coder window)

| Action | Rule |
|---|---|
| Commit | only in a task branch `task/[topic]`. On the main branch — only if ALL files in the index are from `[coder] always` (plan, decisions); `git add` and `git commit` — as separate commands |
| New branch | the name `task/[topic]` (Latin letters, digits, `.` `_` `-`); a second task branch while one exists — stop: one topic at a time |
| Switching branches | only with a clean tree (no uncommitted changes in tracked files — `git status --untracked-files=no`; untracked files do not block); a command after the switch on the same line — stop (the hook sees the branch before the run) |
| Merge | only `git merge --ff-only task/[topic]` while on the main branch, after the human's word: a separate message with the merge word (a mark for 30 minutes, the same session) or the deploy word |
| History | `rebase`, `pull`, `branch -f/-D/-M`, `checkout -B`, `update-ref`, `reset` to a commit on the main branch, `worktree add` — stop |
| push | only the main or the current task branch; `--all`, `--tags`, tags, `a:b` — stop (the `[deploy] push` rule works as before) |
| Deploy | only from the main branch and with a clean tree — in addition to the deploy word |

The merge word inside another window's message or inside a longer phrase does not count — same as the deploy word.
The task branch on the remote repository is deleted by the human after the merge.
A tip: mark the deployed commit with a git tag (for example `prod`) — the human sets it, the hook does not touch tags.

## "Ok" for a commit — with the hash (the spec window's verification, not the hook's)

1. The spec window gives "ok" for a commit after verifying the actual diff line by line, the syntax and the check
   results: `[OK] commit: [short]; diff verified (git diff --stat: N files +X/−Y)`.
2. After the commit the Coder sends the hash and `git show --numstat`. The spec window verifies: numstat = the
   checked diff — and answers `[OK] [hash] verified`. It does not match — the "ok" is void, the Coder gets `[DIFF]`
   with the difference.
3. The "ok" is void if: any file of the topic changed after the verification; a file outside the list got into the
   commit; the hash is different; the tree is not clean after the commit; the checks ran on another state of the tree.
4. Merge and deploy — only for a confirmed hash. In the report to the human — the line "verified: [hash]".
   After the merge the spec window verifies: the tip of the main branch = the confirmed hash.

The hook does not know whether the other window confirmed the hash: the Coder could write a file with such a
confirmation itself. So item 4 is a rule and a verification, not a prohibition of the hook.

## Example (an invented project)

```
[DIFF] CSV export is ready: git diff --stat — 3 files +84/−2; tests PASS 41/41 (raw output: checks/export/run.txt).
[OK] commit: CSV export; diff verified line by line (git diff --stat: 3 files +84/−2), syntax ok, tests 41/41 by the raw file.
[DONE] Commit 3f9a2c1 in task/export; git show --numstat: 80/2 export.py, 3/0 todo.py, 1/0 tests/test_export.py.
[OK] 3f9a2c1 verified (numstat = diff). Merge — on the human's word "merge".
```
