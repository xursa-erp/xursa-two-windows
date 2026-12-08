---
description: Spec window — check a deploy the human made in the Coder window (read-only)
argument-hint: "[deploy commit sha]"
---

You are the spec window (role = spec). Only the human deploys, in the Coder window; you check it. Commit: $ARGUMENTS
Follow the check-diff skill (section "Deploy").

The Coder's deploy order: tests FAIL=0 → backup → deploy → check → push last.
Values come from project.config: [project] container, url; [commands] deploy_check.

First run `/xursa-two-windows:status` (project git, deploy mark) — put its output into the result as is.
Check point by point. Read-only: docker ps / logs / exec without writes, curl GET, git ls-remote.
0. **Hash.** The tip of the project's main branch (`git log -1 --format=%h`) = the hash confirmed at diff review
   ("verified: [sha]"). A different hash is a finding: production got something other than what was reviewed.
1. **Files.** sha256 of the changed files inside the container = the files of the commit
   (`git show --name-only [sha]`).
2. **Backup exists.** `ls -l` of the backup file: time before the deploy, size not zero.
3. **Alive.** [commands] deploy_check → ok. A protected address without a token → 401 (not 200 and not 500).
4. **Restart.** Container start time = deploy time. ALL the project's containers are alive (`docker ps`), not only
   the main one.
5. **Logs.** No errors after the start: `docker logs --since [start time] [container]`.
6. **Data.** If the spec changed data — a before/after count with a read-only query (PRAGMA query_only=ON).
7. **Push.** `git ls-remote origin` = HEAD. If [deploy] push = never or there is no remote — the point reads
   "the human pushes", not an error.

**Without a container** ([project] container is empty — production is a folder or a service without docker)
points 1, 4, 5 go by the production folder:
1. sha256 of the files in the production folder = the files of the commit; the production version file
   (for example VERSION) = the commit.
4. Modification time of the version file = deploy time.
5. No logs — the point is "n/a" (if production has its own log, check it after the deploy time).

The result is a table "checked / how / verdict" and a line in HANDOFF (time from `date`).
Answer in the §0 form: checked myself (command and output) / not checked, according to the Coder.
A statement without evidence in the Coder's report is a finding: verify it yourself or relay it as
"according to the Coder".
Something is wrong — do not fix it: verdict and facts to the human; a spec for the fix goes through /spec.
