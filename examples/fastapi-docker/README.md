# fastapi-docker — an example with a docker stand

An invented project for trying the template where a check needs containers: a tiny API (FastAPI), one compose
service, and a check script that takes the stand lock. The simpler example without docker is
[`examples/todo`](../todo).

## What is inside

| File | What it is |
|---|---|
| `app/main.py` | the API: `GET /health`, `GET /items`, `POST /items` (a list in memory) |
| `tests/test_api.py` | the checks; they run **inside** the stand container against the running service |
| `Dockerfile`, `compose.yaml` | the stand: one service `api`, no published ports |
| `scripts/check.sh` | the run script: lock → build and start → checks → remove the stand → `RESULT:` |
| `project.config.fragment` | the lines for the Coder window's `project.config` |

## How to run

You need docker with compose v2 (`docker compose version`). From the project root:

```
./scripts/check.sh demo
```

The stand is the compose project `verify-demo`; its container is `verify-demo-api-1`. Nothing is published on the
host. The raw output is written outside the project, to `../checks/demo/run.txt`: the first line is `start: …`,
the last is `RESULT: PASS | FAIL | TIME LIMIT, N s`. The first run builds the image and downloads the base image
and the packages, so it needs the network and takes longer.

## The stand lock here

Add the lines from `project.config.fragment` to the Coder window's `project.config`. Then:

- while `check.sh` is running, the Coder window cannot change the project (details —
  [docs/stand-lock.md](../../docs/stand-lock.md));
- `[stand] containers = verify-{name}-*` tells the hook what the stand's containers are called. If the run dies
  and a container remains, the lock is not released by itself: the result may belong to a stand that is still
  alive. Remove the stand (`docker compose -p verify-[name] down -v`): after that the hook releases the lock
  itself at the next write. `/xursa-two-windows:unlock` shows the state at any moment.

`FD_KEEP=1 ./scripts/check.sh demo` leaves the stand running after the run — only to look at it or to see the lock
"in doubt"; remove it yourself afterwards.

## What is checked

The checks of this example do not run in the repository's CI (`tests/ci.sh` needs no docker and no network): CI
only checks the syntax of the files and runs `check.sh` with a substituted `docker` command.

With a real docker the example was run on Linux: the image built, the three checks passed inside the container,
and the stand lock went through its states (the list — [docs/stand-lock.md](../../docs/stand-lock.md), "What the
lock does not do"). The first trial also found two mistakes in the check scripts — they are fixed: `RESULT` is
again the last line of the raw file, and a refused run no longer wipes the raw file of a live run.
