#!/usr/bin/env python3
"""status.py — facts about the state of an xursa-two-windows window. Prints ONLY what a command or a file read
determined; every line is "what: value (how it was determined)". Not determined — "don't know: …". Changes nothing.
The texts are in the language of [project] language (messages.py); no config — by the locale, else English.
Run: bash [plugin]/setup/status.sh  (or /xursa-two-windows:status). Window folder — $CLAUDE_PROJECT_DIR, else current.
"""
import json
import os
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks")
sys.path.insert(0, HOOKS)
from guard import MERGE_TTL, PLUGIN_ROOT, NoConfig, Stop, load_config  # noqa: E402
from lock import describe, run_time, stand_state, unlock_line  # noqa: E402
from messages import T  # noqa: E402


def run(cmd, cwd=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
        return p.returncode, (p.stdout or p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"{type(e).__name__}: {e}"


def line(what, value, how):
    print(f"- {what}: {value}  ({how})")


def mark_line(what, path, ttl):
    """A mark file (deploy, merge): present and how long it still lives, expired, absent or unreadable."""
    how = T("file {path}", path=path)
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        left = ttl - (time.time() - float(m.get("time", 0)))
        line(what, T("present, {min} min left, session {session}", min=int(left // 60),
                     session=m.get("session_id", "?")) if left > 0 else T("present, but expired"), how)
    except FileNotFoundError:
        line(what, T("none"), how)
    except (OSError, ValueError, TypeError, AttributeError) as e:
        line(what, T("cannot be read ({err})", err=type(e).__name__), how)


def main():
    window = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    env = dict(os.environ, CLAUDE_PROJECT_DIR=window)
    try:  # first of all: the config sets the language of every line below
        cfg, problem = load_config(env), None
    except Stop as e:
        cfg, problem = None, e
    print(f"xursa-two-windows status — {time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    line(T("window folder"), window, T("CLAUDE_PROJECT_DIR or the current folder"))

    cache = os.path.realpath(os.path.expanduser("~/.claude/plugins"))
    src = T("Claude Code's plugin cache (installed through a marketplace)") if PLUGIN_ROOT.startswith(cache + os.sep) \
        else T("a folder (--plugin-dir or a manual run)")
    line(T("this plugin instance"), f"{PLUGIN_ROOT} — {src}", T("this script's path"))
    rc, out = run(["claude", "plugin", "list"], cwd=window)  # the local scope depends on the folder — run from the window
    if rc is None:
        line("claude plugin list", T("could not run ({err})", err=out), T("command"))
    else:
        lines = out.splitlines()
        mine = [" ".join(l.strip() for l in lines[i:i + 4]) for i, l in enumerate(lines) if "xursa-two-windows" in l]
        line("claude plugin list", "; ".join(mine) if mine else T("xursa-two-windows is not in the list"),
             T("command in the window folder, code {rc}", rc=rc))

    if isinstance(problem, NoConfig):
        line("project.config", T("none — setup mode (/xursa-two-windows:start)"),
             T("file {path}", path=f"{window}/project.config"))
        return 0
    if problem is not None:
        line("project.config", T("broken: {err}", err=problem), T("parsed by guard.load_config"))
        return 0
    line("project.config", T("present, readable"), T("parsed by guard.load_config"))
    line(T("role"), cfg["role"], "[window] role")
    line(T("project (root)"), cfg["root"], "[project] root")
    line(T("other window (peer)"), cfg["peer"] or T("not set"), "[window] peer")
    line(T("answer language"), cfg["language"], "[project] language")
    line(T("words"), "; ".join(f"{k}: {', '.join(v)}" for k, v in cfg["words"].items()),
         T("[words] + the language's set"))

    rc, head = run(["git", "-C", cfg["root"], "rev-parse", "--short", "HEAD"])
    if rc == 0:
        _, branch = run(["git", "-C", cfg["root"], "rev-parse", "--abbrev-ref", "HEAD"])
        _, st = run(["git", "-C", cfg["root"], "status", "--porcelain"])
        changed = [l[3:].strip() for l in st.splitlines() if l.strip()]
        names = ", ".join(changed[:10]) + (T(" … {n} more", n=len(changed) - 10) if len(changed) > 10 else "")
        line(T("project git"), f"{branch} @ {head}, " + (T("the tree is clean") if not changed else
             T("changed and new files: {n} — {names}", n=len(changed), names=names)),
             "git rev-parse, git status --porcelain")
    elif run(["git", "-C", cfg["root"], "rev-parse", "--is-inside-work-tree"])[0] == 0:
        # a repository without a first commit: HEAD does not resolve yet — that is a state, not an error
        rc, branch = run(["git", "-C", cfg["root"], "symbolic-ref", "--short", "HEAD"])
        line(T("project git"), (f"{branch}, " if rc == 0 and branch else "") + T("no commits yet"),
             "git rev-parse, git symbolic-ref")
    else:
        line(T("project git"), T("don't know ({why})", why=head[:80]), "git rev-parse")

    if cfg["role"] == "coder":
        st, label, reason = stand_state(cfg)
        line(T("stand lock"),
             {"none": T("none — no lock file"),
              "alive": T("alive — run {run} is in progress; {time}", run=describe(label),
                         time=run_time(label, cfg) if label else ""),
              "dead": T("dead — {reason} (the hook will remove the lock file at the next write)", reason=reason),
              "doubt": T("doubt — {reason}; the human can release it: {line}", reason=reason, line=unlock_line())}[st],
             T("file {path}, process by PID", path=cfg["stand_lock"]))
        line(T("run scripts"), ", ".join(cfg["stand_scripts"]) or T("none set"),
             T("[stand] scripts or [commands] stand"))
        line(T("branch mode"), T("on: main «{main}», task branches «{prefix}[topic]»", main=cfg["main"],
                                 prefix=cfg["prefix"]) if cfg["branches"] else "off", "[branches] mode, main, prefix")
        if cfg["branches"]:
            rc, refs = run(["git", "-C", cfg["root"], "for-each-ref", "--format=%(refname:short)", "refs/heads/"])
            work = [b for b in refs.split() if b.startswith(cfg["prefix"])] if rc == 0 else None
            line(T("task branches"), T("don't know") if work is None else (", ".join(work) or T("none")),
                 "git for-each-ref")
            mark_line(T("merge mark"), cfg["merge_mark"], MERGE_TTL)
    mark_line(T("deploy mark"), cfg["mark"], cfg["ttl"])
    if cfg["role"] == "coder":
        try:
            with open(cfg["allowed_files"], encoding="utf-8") as f:
                n = len([l for l in f if l.strip() and not l.strip().startswith("#")])
            line(T("plan file list"), T("present, lines: {n}", n=n), T("file {path}", path=cfg["allowed_files"]))
        except FileNotFoundError:
            line(T("plan file list"), T("none"), T("file {path}", path=cfg["allowed_files"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
