# todo — the sample project for the "two windows" template

A small task list in Python (standard library only). One full cycle is run on it:
spec → plan → diff → check → "deploy" → /deploy-check → saving the session.

```bash
python3 todo.py add "buy bread"
python3 todo.py list
python3 todo.py done 1
python3 -B -m unittest -q     # tests (-B — no __pycache__)
./scripts/check.sh            # a check run under the stand lock, with a time limit
./deploy.sh                   # "deploy": tests → backup → copy to ../prod → VERSION
```

The task for the first cycle: **`list` does not show the creation date.** The date is stored (`created`) but not
printed.

The deploy and production are for learning: a copy of a file into a neighbouring folder, no docker, no network.
