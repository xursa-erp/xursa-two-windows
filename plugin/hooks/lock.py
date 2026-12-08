#!/usr/bin/env python3
"""lock.py — the stand lock: while a check run is going, the Coder window does not change the project.

The result of a check belongs to the tree it ran on. If files are edited during the run, the result is no longer
about that code.

The lock file: {state}/stand.lock (mode 600, created atomically), fields pid / start / name / date / cmd.
ONLY the run script sets and releases it (the list — [stand] scripts in project.config, [commands] stand by default):
    python3 [plugin]/hooks/lock.py lock [name] $$       — at the start of the script; taken — code 1, do not start
    python3 [plugin]/hooks/lock.py release $$           — at the end (trap ... EXIT)
The script takes the plugin path from the file {state}/plugin.path (mark.py writes it at session start).
The human:
    python3 [plugin]/hooks/lock.py state                — show the state (changes nothing)
    python3 [plugin]/hooks/lock.py limit                — the run limit in seconds ([stand] timeout_min)
    python3 [plugin]/hooks/lock.py unlock               — remove a dead or broken lock file; not a live run
lock / release / unlock are forbidden to the window by the guard.py hook; besides, lock and release check for
themselves: the PID is an ancestor of this call, and it is the process of a run script.

States: none — no lock file; alive — the process is alive and its start time matches; dead — the process is gone
and there are no stand containers (the hook removes the lock file, a line in guard.log); doubt — cannot be checked
or containers remain: the lock holds.
"""
import fnmatch
import os
import re
import shlex
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import messages  # noqa: E402 — texts in the language of [project] language
from messages import T  # noqa: E402

NAME =re.compile(r"[a-z0-9][a-z0-9-]*")
INTERPRETERS = re.compile(r"(ba|z|da)?sh|python[0-9.]*|node|perl|ruby|env")


class Doubt(Exception):
    """A fact about the process could not be obtained."""


def _ps(pid, field):
    try:
        p = subprocess.run(["ps", "-o", f"{field}=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        raise Doubt(T("ps did not answer ({err})", err=type(e).__name__))
    return p.returncode, p.stdout.strip()


def proc_info(pid):
    """The process is alive → {"start", "argv", "cwd", "ppid"}; not alive → None; cannot tell → Doubt."""
    if os.path.isdir("/proc/self"):
        try:
            with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
                rest = f.read().rsplit(")", 1)[1].split()
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        except FileNotFoundError:
            return None
        except ProcessLookupError:
            return None
        except (OSError, IndexError) as e:
            raise Doubt(T("/proc/{pid} cannot be read ({err})", pid=pid, err=type(e).__name__))
        if rest[0] == "Z":  # a zombie: the process has ended
            return None
        try:
            cwd = os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            cwd = None
        return {"start": rest[19], "argv": argv, "cwd": cwd, "ppid": int(rest[1])}
    rc, start = _ps(pid, "lstart")  # the fallback without /proc (macOS, BSD)
    if rc != 0 or not start:
        return None
    rc2, command = _ps(pid, "command")
    rc3, ppid = _ps(pid, "ppid")
    if rc2 != 0 or rc3 != 0 or not ppid.strip().isdigit():
        raise Doubt(T("ps did not show the process command"))
    try:
        argv = shlex.split(command)
    except ValueError:
        argv = command.split()
    return {"start": start, "argv": argv, "cwd": None, "ppid": int(ppid)}


def is_stand_script(info, cfg):
    """The process is a run script: the file itself (argv[0]) or an interpreter with the file as the first
    argument (bash script.sh)."""
    argv = info["argv"]
    if not argv:
        return False
    cands = [argv[0]]
    if INTERPRETERS.fullmatch(os.path.basename(argv[0])):
        cands += [a for a in argv[1:3] if not a.startswith("-")][:1]
    bases = [b for b in (info["cwd"], cfg["root"], cfg["window"]) if b]
    for c in cands:
        for b in bases:
            if os.path.realpath(os.path.join(b, c)) in cfg["stand_scripts"]:
                return True
    return False


def is_ancestor(pid, of_pid):
    cur, seen = of_pid, 0
    while cur and cur != 1 and seen < 64:
        if cur == pid:
            return True
        info = proc_info(cur)
        if not info:
            return False
        cur, seen = info["ppid"], seen + 1
    return cur == pid


def read_label(path):
    """The lock file → dict; no file → None; broken → Doubt."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as e:
        raise Doubt(T("the lock file cannot be read ({err})", err=type(e).__name__))
    d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    if not d.get("pid", "").isdigit() or not NAME.fullmatch(d.get("name", "")) or not d.get("start"):
        raise Doubt(T("the lock file is broken (pid, name or start)"))
    return d


def containers_left(name, cfg):
    """Whether this run's stand containers exist. No pattern set — docker is not asked."""
    pattern = cfg.get("stand_containers") or ""
    if not pattern:
        return False
    pattern = pattern.replace("{name}", name)
    try:
        p = subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as e:
        raise Doubt(T("docker did not answer ({err})", err=type(e).__name__))
    if p.returncode != 0:
        raise Doubt(T("docker did not answer (non-zero code)"))
    return any(fnmatch.fnmatchcase(n.strip(), pattern) for n in p.stdout.splitlines() if n.strip())


def stand_state(cfg):
    """→ (state, lock file fields or None, reason). Changes nothing."""
    path = cfg["stand_lock"]
    try:
        label = read_label(path)
    except Doubt as e:
        return "doubt", None, str(e)
    if label is None:
        return "none", None, ""
    try:
        info = proc_info(int(label["pid"]))
        if info and info["start"] == label["start"]:
            return "alive", label, ""
        if containers_left(label["name"], cfg):
            return "doubt", label, T("the run process is not alive, but stand containers remain")
    except Doubt as e:
        return "doubt", label, str(e)
    return "dead", label, (T("the run process is not alive") if not info else
                           T("the PID is taken by another process (a different start time)"))


def log(cfg, text):
    try:
        os.makedirs(cfg["state"], exist_ok=True)
        with open(os.path.join(cfg["state"], "guard.log"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")
    except OSError:
        pass


def release_dead(cfg, label, reason):
    try:
        os.remove(cfg["stand_lock"])
    except FileNotFoundError:
        pass
    log(cfg, T("stand lock released: run {name} (PID {pid}) — {reason}",
               name=label["name"], pid=label["pid"], reason=reason))


def describe(label):
    if not label:
        return T("the lock file cannot be read")
    return T("{name} (PID {pid}, since {date})", name=label["name"], pid=label["pid"], date=label.get("date", "?"))


def run_time(label, cfg):
    """"running N min, limit M min" by the lock file's date; the limit is over — say so. The lock is not
    released by that."""
    limit = int(cfg["stand_timeout"] // 60)
    try:
        spent = time.time() - time.mktime(time.strptime(label.get("date", ""), "%Y-%m-%d %H:%M:%S"))
    except (ValueError, AttributeError, OverflowError):
        return T("the start time cannot be read, limit {limit} min", limit=limit)
    if spent > cfg["stand_timeout"]:
        return T("running {spent} min, limit {limit} min — LIMIT EXCEEDED: the run seems to be hung",
                 spent=int(spent // 60), limit=limit)
    return T("running {spent} min, limit {limit} min", spent=int(spent // 60), limit=limit)


def unlock_line():
    return f"! python3 {os.path.abspath(__file__)} unlock"


def blocked(cfg):
    """For guard.py: None — writing is allowed; otherwise the reason. Removes a dead lock file itself."""
    state, label, reason = stand_state(cfg)
    if state == "none":
        return None
    if state == "dead":
        release_dead(cfg, label, reason)
        return None
    if state == "alive":
        return T("run {run} is in progress — writing to the project is forbidden until it ends", run=describe(label))
    return T("[BLOCKER] the stand lock is in doubt: {reason}; run {run}. Writing to the project is forbidden "
             "until the human releases the lock: {line}", reason=reason, run=describe(label), line=unlock_line())


# ---------- command line ----------

def find_window():
    w = os.environ.get("CLAUDE_PROJECT_DIR")
    if w:
        return os.path.realpath(w)
    cur = os.path.realpath(os.getcwd())
    while True:
        if os.path.isfile(os.path.join(cur, "project.config")):
            return cur
        up = os.path.dirname(cur)
        if up == cur:
            return None
        cur = up


def owner_check(pid, cfg):
    """The PID is a live ancestor of this call and the process of a run script. Otherwise the refusal text."""
    try:
        info = proc_info(pid)
        if not info:
            return T("process {pid} does not exist", pid=pid)
        if not is_ancestor(pid, os.getppid()):
            return T("process {pid} is not the one that called lock.py (the lock is set and released by the run "
                     "script itself)", pid=pid)
    except Doubt as e:
        return T("cannot check process {pid}: {err}", pid=pid, err=e)
    if not is_stand_script(info, cfg):
        return T("process {pid} is not a run script from [stand] scripts ({scripts})", pid=pid,
                 scripts=", ".join(cfg["stand_scripts"]) or T("the list is empty"))
    return None, info


def main(argv):
    messages.set_language(messages.from_env(os.environ))  # before the config the language comes from the environment
    mode = argv[1] if len(argv) > 1 else ""
    if mode not in ("lock", "release", "state", "unlock", "limit"):
        print(T("lock.py: lock [name] [PID] | release [PID] | state | unlock | limit"), file=sys.stderr)
        return 2
    from guard import Stop, load_config  # noqa: E402 — here, so that guard can import this module
    window = find_window()
    if not window:
        print(T("lock.py: project.config not found (run it from the window folder)"), file=sys.stderr)
        return 2
    try:
        cfg = load_config(dict(os.environ, CLAUDE_PROJECT_DIR=window))
    except Stop as e:
        print(f"lock.py: project.config: {e}", file=sys.stderr)
        return 2
    path = cfg["stand_lock"]
    if mode == "limit":  # the run limit in seconds — for the run script ([stand] timeout_min)
        print(int(cfg["stand_timeout"]))
        return 0
    state, label, reason = stand_state(cfg)

    if mode == "state":
        text = {"none": T("none — no lock file, writing to the project is not limited by the lock"),
                "alive": T("alive — run {run} is in progress; {time}", run=describe(label),
                           time=run_time(label, cfg) if label else ""),
                "dead": T("dead — {reason}; the hook will remove the lock file at the next write (run {run})",
                          reason=reason, run=describe(label)),
                "doubt": T("doubt — {reason}; run {run}. To release: {line}", reason=reason, run=describe(label),
                           line=unlock_line())}[state]
        print(T("stand lock: {text}\nlock file: {path}", text=text, path=path))
        return 0

    if mode == "unlock":
        if state == "none":
            print(T("stand lock: no lock file — nothing to release"))
            return 0
        if state == "alive":
            print(T("stand lock: run {run} is in progress — not releasing a live run. Wait for it to end or stop "
                    "the run itself.", run=describe(label)), file=sys.stderr)
            return 1
        if state == "doubt" and label is not None:
            print(T("stand lock: {reason} — not releasing. First remove the cause (stop the stand containers, "
                    "check docker), then repeat.", reason=reason), file=sys.stderr)
            return 1
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        why = reason or T("the lock file is broken")
        log(cfg, T("stand lock released by the human (unlock): {reason}", reason=why))
        print(T("stand lock released: {reason}", reason=why))
        return 0

    pid_arg = argv[3] if mode == "lock" and len(argv) > 3 else argv[2] if mode == "release" and len(argv) > 2 else ""
    if not pid_arg.isdigit():
        print(T("lock.py: the PID of the run script is needed (in bash — $$)"), file=sys.stderr)
        return 2
    pid = int(pid_arg)
    res = owner_check(pid, cfg)
    if isinstance(res, str):
        print(T("lock.py {mode}: refused — {why}", mode=mode, why=res), file=sys.stderr)
        return 1
    info = res[1]

    if mode == "release":
        if label is None or int(label["pid"]) != pid:
            print(T("lock.py release: refused — the lock file does not belong to this process ({whose})",
                    whose=describe(label) if label else T("no lock file")), file=sys.stderr)
            return 1
        os.remove(path)
        return 0

    name = argv[2] if len(argv) > 2 else ""
    if not NAME.fullmatch(name):
        print(T("lock.py lock: the run name — lowercase Latin letters, digits and «-»"), file=sys.stderr)
        return 2
    if state in ("alive", "doubt"):
        print(T("lock.py lock: refused — the lock is taken: {reason} ({run})",
                reason=reason or T("a run is in progress"), run=describe(label)), file=sys.stderr)
        return 1
    if state == "dead":
        release_dead(cfg, label, reason)
    os.makedirs(cfg["state"], exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print(T("lock.py lock: refused — the lock has just been taken by another run"), file=sys.stderr)
        return 1
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(f"pid={pid}\nstart={info['start']}\nname={name}\ndate={time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"cmd={' '.join(info['argv']).replace(chr(10), ' ')[:500]}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
