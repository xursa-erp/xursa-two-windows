#!/usr/bin/env python3
"""guard.py — the guard hook of the "two windows" template (PreToolUse, every tool).

Reads project.config from $CLAUDE_PROJECT_DIR (the window's folder). The window's role:
  spec   — spec window (reviewer; the old name tz is accepted): only reads the project; writes to its own window
           folder, memory and temporary files; git, docker, the database — read-only.
  coder  — Coder window: writes in the project only to files from the plan's list (allowed-files);
           deploy — only after the human's word (the mark from mark.py); rollbacks, data deletion, --force — stop.
Common to both roles:
  - inside the lock folders (~ by default) only the window folder, the project, the window's memory and the
    read/write lists are reachable;
  - forbid paths and banned_names — neither read nor written; ssh/scp/gh — only the human;
  - the window does not change its own settings (.claude/settings*.json, project.config, the plugin, the deploy mark).
No config, a broken config, an error of the hook itself — everything stops (fail closed), with the reason in stderr.
The texts are in the language of [project] language (messages.py).
This is a fence, not a wall: the hook may not see eval, $VARIABLES, a write from python/node.
Bypassing the hook is a violation of the window's rules even when the hook let it through. The hook does not
replace the reviewer's check of the diff.
Standard library only, Python 3.8+.
"""
import configparser
import fnmatch
import glob
import json
import os
import re
import shlex
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # leave no __pycache__ in the plugin folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from words import KEYS as WORD_KEYS, LABELS, label_of, resolve as resolve_words  # noqa: E402
import messages  # noqa: E402 — texts in the language of [project] language
from messages import T  # noqa: E402
import lock as stand  # noqa: E402 — the stand lock

PLUGIN_ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROLES = ("spec", "coder")
ROLE_ALIASES = {"tz": "spec"}  # the old name of the spec window's role — accepted as a synonym
KNOWN = {
    "project": {"name", "owner", "root", "language", "container", "url"},
    "window": {"role", "state", "peer"},
    "boundary": {"lock", "read", "write", "forbid", "banned_names"},
    "commands": {"test", "deploy_check", "deploy", "stand", "cleanup"},
    "deploy": {"word", "ttl_min", "push", "match"},
    "coder": {"allowed_files", "always", "protect"},
    "guard": {"deny"},
    "words": set(WORD_KEYS),
    "branches": {"mode", "main", "prefix"},
    "stand": {"scripts", "containers", "timeout_min"},
}
# git that changes files of the working tree: during a stand run — stop
GIT_TREE_WRITE = {"checkout", "switch", "merge", "reset", "stash", "apply", "cherry-pick", "am", "rm", "mv", "clean",
                  "restore", "revert", "rebase", "pull"}
LOCK_CALL = re.compile(r"\block\.py['\"]?\s+['\"]?(lock|release|unlock)\b")
MERGE_TTL = 1800  # the merge mark lives 30 minutes
BRANCH_TAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # the topic name after prefix: no "/", spaces or ".."
PATH_FIELDS = ("file_path", "path", "notebook_path")
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
SEARCH_TOOLS = {"Grep", "Glob", "LS"}
DB_EXT = (".db", ".sqlite", ".sqlite3")

SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", "$(", "`", "|&", ";;"}
SKIP_WORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{", "}",
              "time", "sudo", "nice", "nohup", "env", "command", "exec", "timeout", "xargs"}
REDIR_WRITE = {">", ">>", ">|", "&>", "&>>"}
DEV_OK = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}
RECURSIVE = {"find", "du", "tar", "zip", "rsync", "tree", "locate", "rg", "ag", "fd", "updatedb"}
WRITE_ALL = {"rm", "rmdir", "touch", "mkdir", "mv", "truncate", "chmod", "chown", "chgrp", "tee", "shred", "unlink"}
WRITE_LAST = {"cp", "install", "ln", "rsync"}
WRITE_CMDS = WRITE_ALL | WRITE_LAST | {"sed", "perl", "awk", "dd", "patch"}
NO_NET = {"ssh", "scp", "sftp", "gh", "nc", "ncat", "socat", "telnet", "ftp"}
SHELLS = {"bash", "sh", "zsh", "dash"}
SCRIPT_RUNNERS = re.compile(r"python[0-9.]*|node|bash|sh|zsh|dash|perl|ruby")

GIT_READ = {"log", "show", "diff", "status", "ls-remote", "rev-parse", "blame", "ls-files", "cat-file", "grep",
            "describe", "shortlog", "rev-list", "ls-tree", "show-ref", "for-each-ref", "merge-base", "help",
            "version", ""}
GIT_READ_FLAGGED = {"branch", "tag", "config", "remote", "reflog", "stash"}
DOCKER_READ = {"ps", "inspect", "logs", "images", "top", "port", "diff", "history", "stats", "version"}
COMPOSE_READ = {"ps", "logs", "config", "ls", "images", "top", "version"}
COMPOSE_DEPLOY = {"up", "restart", "stop", "down", "start"}
DOCKER_DEPLOY = {"restart", "stop", "start"}
KUBE_READ = {"get", "describe", "logs", "version", "top", "explain", "api-resources"}
SYSTEM_READ = {"systemctl": {"status", "show", "list-units", "list-timers", "is-active", "cat"},
               "service": {"--status-all"},
               "terraform": {"plan", "validate", "fmt", "version", "show"},
               "helm": {"list", "status", "version", "get", "template"}}
SYSTEM_STOP = set(SYSTEM_READ) | {"reboot", "shutdown", "poweroff", "halt", "ansible-playbook"}
PUBLISH = re.compile(r"\b(npm|pnpm|yarn)\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgem\s+push\b")
INSTALL = re.compile(r"\b(pip[0-9.]*|python[0-9.]*\s+-m\s+pip)\s+install\b|\b(npm|pnpm)\s+(install|i|ci|add)\b|"
                     r"\byarn\s+add\b|\b(apt|apt-get|dnf|yum|apk|brew)\s+(install|remove|purge|upgrade)\b")
CURL_UPLOAD = re.compile(r"^(-T|--upload-file|-d|--data.*|-F|--form.*|--json)$")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
WRITE_CODE = re.compile(r"open\([^)]*['\"][wax]\+?b?['\"]|\.write_(text|bytes)\(|\bshutil\.|"
                        r"\bos\.(remove|unlink|rename|replace|makedirs|mkdir|rmdir)\b|\.unlink\(|\.rename\(|"
                        r"\.mkdir\(|\.rmdir\(|writeFile|appendFile|\bfs\.(rm|unlink|rename|mkdir)")
WRITE_LIT = re.compile(r"""\bopen\(\s*[rRbBuU]?(['"])([^'"\n]+)\1\s*,\s*(?:mode\s*=\s*)?['"][wax]""")
PATH_LIT = re.compile(r"""Path\(\s*[rR]?(['"])([^'"\n]+)\1\s*\)\s*\.(?:write_text|write_bytes)\(""")
SQL_WRITE = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|VACUUM|ATTACH)\b|\.commit\(")
DB_USE = re.compile(r"\bsqlite3\b|\.connect\(|psycopg|pymysql|\.execute\(")
QUERY_ONLY = re.compile(r"query_only\s*=\s*(ON|1|true)", re.I)
SELF_NAMES = ("settings.json", "settings.local.json", "project.config", "deploy.mark", "merge.mark", "guard.py",
              "hooks.json")


class Stop(Exception):
    pass


class NoConfig(Stop):
    """The window folder has no project.config — setup mode (/xursa-two-windows:start)."""
    def __init__(self, window):
        super().__init__(T("the window folder {window} has no project.config", window=window))
        self.window = window


INSTALLER = os.path.join(PLUGIN_ROOT, "setup", "install.sh")
STATUS = os.path.join(PLUGIN_ROOT, "setup", "status.sh")
INSTALLER_ROOT = os.path.join(os.path.dirname(PLUGIN_ROOT), "install.sh")  # the short path in the repository root
SETUP_TTL = 600  # the "yes" to installation lives 10 minutes
SETUP_KEYS = {"--role", "--project", "--window", "--peer", "--name", "--owner", "--language", "--test", "--deploy",
              "--deploy-check", "--branches"} | {f"--word-{k}" for k in WORD_KEYS}
def uninstall_hint():
    return T("If this folder is not meant for two windows, the plugin is loaded in the wrong place. "
             "Check: claude plugin list. Only if xursa-two-windows is enabled there at user level (user) — "
             "reinstall it into the right folders: claude plugin uninstall xursa-two-windows@xursa --scope user, "
             "then in the window folder: claude plugin install xursa-two-windows@xursa --scope local.")


def setup_mark_path(window):
    return os.path.join(window, ".two-windows", "setup.mark")

# ---------- config ----------

def split_paths(v):
    return [x.strip() for x in re.split(r"[,\n]", v or "") if x.strip()]


def split_lines(v):
    return [x.strip() for x in (v or "").split("\n") if x.strip()]


def resolve(p, base):
    p = os.path.expanduser(os.path.expandvars(p))
    if not os.path.isabs(p):
        p = os.path.join(base, p)
    return os.path.realpath(p)


def memory_dir(window):
    return os.path.realpath(os.path.join(os.path.expanduser("~"), ".claude", "projects",
                                         re.sub(r"[^A-Za-z0-9]", "-", window)))


def scratch_dir(window):
    """Claude Code's temporary folder for this window's sessions: [tmp]/claude-[uid]/[window folder with "-"].
    Needed when lock closes other sessions' temporary folders (for example, lock = ~, /tmp/claude-0)."""
    uid = os.getuid() if hasattr(os, "getuid") else 0
    return os.path.join(os.path.realpath(tempfile.gettempdir()), f"claude-{uid}",
                        re.sub(r"[^A-Za-z0-9]", "-", window))


def load_config(env):
    messages.set_language(messages.from_env(env))  # before the config the language comes from the environment
    pdir =env.get("CLAUDE_PROJECT_DIR")
    if not pdir:
        raise Stop(T("CLAUDE_PROJECT_DIR is not set — cannot find project.config."))
    window = os.path.realpath(pdir)
    path = os.path.join(window, "project.config")
    if not os.path.lexists(path):
        raise NoConfig(window)
    if not os.path.isfile(path):
        raise Stop(T("{path} is not a file. Only the human edits it.", path=path))
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#",),
                                   default_section="__no_defaults__")
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise Stop(T("project.config cannot be read: {err}", err=f"{type(e).__name__}: {e}"))
    messages.set_language(messages.from_config_text(raw))  # a config exists — its language (not set — en)
    try:
        cp.read_string(raw)
    except configparser.Error as e:
        raise Stop(T("project.config cannot be read: {err}", err=f"{type(e).__name__}: {e}"))
    for sec in cp.sections():
        if sec not in KNOWN:
            raise Stop(T("project.config: unknown section [{sec}]. Known: {known}.", sec=sec, known=", ".join(KNOWN)))
        for key in cp[sec]:
            if key not in KNOWN[sec]:
                raise Stop(T("project.config: unknown key «{key}» in [{sec}]. Known: {known}.",
                             key=key, sec=sec, known=", ".join(sorted(KNOWN[sec]))))
    get = lambda sec, key, d="": (cp.get(sec, key, fallback="") or d).strip()  # noqa: E731
    messages.set_language(get("project", "language", "en"))
    role = get("window", "role")
    role = ROLE_ALIASES.get(role, role)
    if role not in ROLES:
        raise Stop(T("project.config: [window] role = «{role}» — must be spec or coder.", role=role))
    if not get("project", "root"):
        raise Stop(T("project.config: [project] root is not set — the project code folder."))
    push = get("deploy", "push", "allow")
    if push not in ("allow", "mark", "never"):
        raise Stop(T("project.config: [deploy] push = «{push}» — must be allow, mark or never.", push=push))
    try:
        ttl = float(get("deploy", "ttl_min", "30"))
    except ValueError:
        raise Stop(T("project.config: [deploy] ttl_min — must be a number of minutes."))

    def regexes(sec, key, default=""):
        out = []
        for r in split_lines(cp.get(sec, key, fallback="") or default):
            try:
                out.append(re.compile(r))
            except re.error as e:
                raise Stop(T("project.config: [{sec}] {key}: bad regex «{rx}» ({err}).", sec=sec, key=key, rx=r, err=e))
        return out

    branches = get("branches", "mode", "off")
    if branches not in ("on", "off"):
        raise Stop(T("project.config: [branches] mode = «{mode}» — must be on or off.", mode=branches))
    b_main, b_prefix = get("branches", "main", "main"), get("branches", "prefix", "task/")
    if re.search(r"\s|\.\.", b_main + b_prefix) or b_main.startswith(b_prefix):
        raise Stop(T("project.config: [branches] main and prefix — no spaces and no «..»; "
                     "main must not start with prefix."))

    paths = lambda sec, key, d="": [resolve(p, window) for p in split_paths(get(sec, key, d))]  # noqa: E731
    root = resolve(get("project", "root"), window)
    state = resolve(get("window", "state", ".two-windows"), window)
    cfg = {
        "role": role,
        "window": window,
        "root": root,
        "root_raw": get("project", "root"),
        "state": state,
        "mark": os.path.join(state, "deploy.mark"),
        "merge_mark": os.path.join(state, "merge.mark"),
        "branches": branches == "on",
        "main": b_main,
        "prefix": b_prefix,
        "lock": paths("boundary", "lock", "~"),
        "read": paths("boundary", "read"),
        "write": paths("boundary", "write"),
        "forbid": paths("boundary", "forbid"),
        "banned": regexes("boundary", "banned_names"),
        "deny": regexes("guard", "deny"),
        "deploy_cmd": get("commands", "deploy"),
        "deploy_match": regexes("deploy", "match"),
        "language": get("project", "language", "en"),
        "peer": resolve(get("window", "peer"), window) if get("window", "peer") else "",
        "ttl": ttl * 60,
        "push": push,
        "allowed_files": resolve(get("coder", "allowed_files", os.path.join(state, "allowed-files.txt")), root),
        "always": [resolve(p, root) for p in split_paths(get("coder", "always"))],
        "protect": [resolve(p, root) for p in split_paths(get("coder", "protect"))],
        "container": get("project", "container"),
        "memory": memory_dir(window),
        "scratch": scratch_dir(window),
        "tmp": sorted({os.path.realpath(tempfile.gettempdir()), os.path.realpath("/tmp")}),
    }
    try:
        cfg["words"] = resolve_words(cfg["language"], {k: get("words", k) for k in WORD_KEYS},
                                     legacy_deploy=get("deploy", "word"))
    except ValueError as e:
        raise Stop(f"project.config: {e}.")
    scripts = split_paths(get("stand", "scripts"))
    if not scripts and get("commands", "stand"):
        try:
            scripts = shlex.split(get("commands", "stand"))[:1]
        except ValueError:
            scripts = []
    cfg["stand_scripts"] = [resolve(p, root) for p in scripts]
    cfg["stand_containers"] = get("stand", "containers")
    try:
        cfg["stand_timeout"] = float(get("stand", "timeout_min", "30")) * 60
    except ValueError:
        raise Stop(T("project.config: [stand] timeout_min — must be a number of minutes."))
    if cfg["stand_timeout"] <= 0:
        raise Stop(T("project.config: [stand] timeout_min — must be a number of minutes greater than zero."))
    cfg["stand_lock"] = os.path.join(state, "stand.lock")
    cfg["plugin_path"] = os.path.join(state, "plugin.path")
    if root == "/" or root in cfg["lock"]:
        raise Stop(T("project.config: root = «{root}» — that is the whole lock folder, the boundary loses its meaning.",
                     root=root))
    cfg["protected"] = [os.path.join(window, "project.config"), PLUGIN_ROOT, cfg["mark"], cfg["merge_mark"],
                        cfg["stand_lock"], cfg["plugin_path"], os.path.join(state, "guard.log"),
                        setup_mark_path(window),
                        INSTALLER_ROOT] + [
        os.path.join(d, ".claude", n) for d in (window, root) for n in ("settings.json", "settings.local.json")]
    return cfg


# ---------- paths ----------

def under(p, base):
    return p == base or p.startswith(base.rstrip("/") + "/")


def norm(path, cwd):
    return resolve(path, cwd)


def why_no_read(p, cfg):
    if any(under(p, f) for f in cfg["forbid"]):
        return T("it is in the forbid list")
    if any(under(p, l) for l in cfg["lock"]):
        allowed = [cfg["window"], cfg["root"], cfg["memory"], cfg["scratch"], PLUGIN_ROOT] + cfg["read"] + cfg["write"]
        if not any(under(p, a) for a in allowed):
            return T("it is outside the window folder and the project")
    return None


def plan_entries(cfg):
    p = cfg["allowed_files"]
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8", errors="replace") as f:
        return [s.strip() for s in f if s.strip() and not s.strip().startswith("#")]


def in_plan(p, entries, cfg):
    rel = os.path.relpath(p, cfg["root"])
    for e in entries:
        e = e.lstrip("./") if e.startswith("./") else e
        if e.endswith("/") and (rel == e.rstrip("/") or rel.startswith(e)):
            return True
        if fnmatch.fnmatchcase(rel, e):
            return True
    return False


def why_no_write_project(p, cfg):
    """Coder window, a write inside the project: only "always allowed" and the plan's files."""
    if p == cfg["allowed_files"] or any(under(p, a) for a in cfg["always"]):
        return None
    held = stand_held(cfg)
    if held:
        return held
    if any(under(p, d) for d in cfg["protect"]) or p.endswith(DB_EXT):
        return T("project data and backups are changed only by the human (or by the cleanup script on their word)")
    entries = plan_entries(cfg)
    rel_list = os.path.relpath(cfg["allowed_files"], cfg["root"])
    ok = cfg["words"]["ok"][0]
    if entries is None:
        return T("there is no plan file list ({rel}) — first the plan and the human's «{ok}», then the list",
                 rel=rel_list, ok=ok)
    if not in_plan(p, entries, cfg):
        return T("the file is not in the plan list ({rel}) — extend the plan and get «{ok}»", rel=rel_list, ok=ok)
    return None


def stand_held(cfg):
    """The stand lock (Coder window): None — free, otherwise the reason. Once per hook call."""
    if cfg["role"] != "coder":
        return None
    if "_stand" not in cfg:
        cfg["_stand"] = stand.blocked(cfg)
    return cfg["_stand"]


def why_no_write(p, cfg):
    if p in DEV_OK:
        return None
    r = why_no_read(p, cfg)
    if r:
        return r
    if any(under(p, x) for x in cfg["protected"]):
        return T("window settings, the hook and the deploy mark are changed only by the human")
    if cfg["role"] == "coder" and under(p, cfg["root"]):
        return why_no_write_project(p, cfg)
    if cfg["role"] == "spec" and under(p, cfg["root"]) and not under(p, cfg["window"]):
        return T("the spec window only reads the project — edits are made by the Coder window")
    if any(under(p, w) for w in [cfg["window"], cfg["memory"], cfg["scratch"]] + cfg["write"]):
        return None
    if any(under(p, l) for l in cfg["lock"]):
        return T("it is outside the window folder")
    if any(under(p, t) for t in cfg["tmp"]):
        return None
    return T("writing outside the window folder and temporary files")


def check_path(raw, cwd, what, cfg, write=False):
    p = norm(raw, cwd)
    targets = [p]
    if any(ch in raw for ch in "*?["):
        targets += [os.path.realpath(h) for h in glob.glob(p, recursive=True)[:2000]]
    for t in targets:
        r = why_no_write(t, cfg) if write else why_no_read(t, cfg)
        if r:
            raise Stop(T("{what}: write «{raw}» — {r}.", what=what, raw=raw, r=r) if write else
                       T("{what}: read «{raw}» — {r}.", what=what, raw=raw, r=r))
    return p


def is_ancestor_of_lock(p, cfg):
    """A walk from here (find, grep -r, Grep over a folder) would enter what is forbidden."""
    return p == "/" or any(under(l, p) for l in cfg["lock"])


# ---------- text: a command, code, a script ----------

def check_text(text, what, cfg):
    """Banned names and paths inside lock — in any text."""
    for rx in cfg["banned"]:
        m = rx.search(text)
        if m:
            raise Stop(T("{what}: mention of «{name}» — a banned name (banned_names).", what=what, name=m.group(0)))
    prefixes = [r"\$\{HOME\}", r"\$HOME", r"~(?=/|$|[\s'\"])"] + [re.escape(l) for l in cfg["lock"] if l != "/"]
    ref = re.compile(r"(?:%s)(/[^\s'\"`;|&()<>]*)?" % "|".join(prefixes))
    for m in ref.finditer(text):
        p = norm(m.group(0), cfg["window"])
        r = why_no_read(p, cfg)
        if r and p not in cfg["lock"]:
            raise Stop(T("{what}: path «{path}» — {r}.", what=what, path=m.group(0), r=r))
    for f in cfg["forbid"]:
        if f in text:
            raise Stop(T("{what}: path «{path}» — {r}.", what=what, path=f, r=T("it is in the forbid list")))


def write_targets(text):
    """Write targets in code: (explicit path strings, whether there is a write with an implicit target —
    a variable, shutil, os.remove …)."""
    lits = [m.group(2) for m in WRITE_LIT.finditer(text)] + [m.group(2) for m in PATH_LIT.finditer(text)]
    return lits, sum(1 for _ in WRITE_CODE.finditer(text)) > len(lits)


def check_code(text, what, cwd, cfg):
    """python/node/… code: names and paths, self-protection; for the spec window — a write to the project and
    a write to the database. The write target is given as a string — the target itself is checked (like Write);
    an implicit target — cautiously, by the words in the text."""
    check_text(text, what, cfg)
    if WRITE_CODE.search(text):
        lits, opaque = write_targets(text)
        for p in lits:
            check_path(p, cwd, what, cfg, write=True)
        if opaque and any(n in text for n in SELF_NAMES):
            raise Stop(T("{what}: the code writes to an unknown target, and the text mentions window settings or "
                         "the hook. Give the write target as an explicit string (open('file', 'w')) so the hook "
                         "can check it.", what=what))
        if opaque and cfg["role"] == "spec" and (cfg["root"] in text or cfg["root_raw"] in text
                                               or under(cwd, cfg["root"])):
            raise Stop(T("{what}: code with a write next to the project — the spec window only reads the project.",
                         what=what))
    if cfg["role"] == "spec":
        check_db_text(text, what)


def check_db_text(text, what):
    if SQL_WRITE.search(text):
        raise Stop(T("{what}: a database write ({op}) — the spec window is read-only.",
                     what=what, op=SQL_WRITE.search(text).group(0)))
    if DB_USE.search(text) and not QUERY_ONLY.search(text):
        raise Stop(T("{what}: database access without PRAGMA query_only=ON — the spec window is read-only.",
                     what=what))


# ---------- Bash ----------

def split_heredocs(cmd):
    bodies = []

    def cut(m):
        bodies.append(m.group(3))
        return m.group(0).split("\n", 1)[0] + "\n"
    return HEREDOC.sub(cut, cmd), bodies


def tokenize(cmd):
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    return list(lex)


def segments(tokens):
    seg = []
    for t in tokens:
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def read_file(p):
    if os.path.isfile(p) and os.path.getsize(p) < 500_000:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    return None


def nonflags(args):
    return [a for a in args if not a.startswith("-")]


def mark_alive(path, session, ttl):
    """The mark was set by mark.py on the human's word: the same session, not older than ttl."""
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        return m.get("session_id") == session and 0 <= time.time() - float(m.get("time", 0)) < ttl
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def mark_ok(cfg, session):
    return mark_alive(cfg["mark"], session, cfg["ttl"])


def need_mark(what, cfg, state, deploy=True):
    if cfg["role"] != "coder":
        raise Stop(T("{what} — deploy and restart are not available to the spec window: the Coder window does "
                     "that on the human's word.", what=what))
    if not mark_ok(cfg, state["session"]):
        raise Stop(T("{what} — deploy only after the human's word: a separate message «{word}» in this session "
                     "(the mark lives {min} min).", what=what, word=cfg["words"]["deploy"][0],
                     min=int(cfg["ttl"] // 60)))
    if deploy and stand_held(cfg):
        raise Stop(T("{what} — {held}. Deploy after the run ends.", what=what, held=stand_held(cfg)))
    if deploy and cfg["branches"]:
        if state.get("branch_changed"):
            raise Stop(T("{what} — right after a branch switch in the same command: deploy as a separate command.",
                         what=what))
        cur = git_branch(cfg["root"])
        if cur != cfg["main"]:
            raise Stop(T("{what} — deploy only from the main branch «{main}», now «{cur}». First merge the task "
                         "branch (--ff-only, on the human's word).", what=what, main=cfg["main"],
                         cur=cur or T("no branch")))
        if git_dirty(cfg["root"]):
            raise Stop(T("{what} — deploy only with a clean tree: there are uncommitted changes (git status).",
                         what=what))


# ---------- branches ([branches] mode = on, Coder window) ----------

def git_out(workdir, *args):
    """Read-only git for the hook itself. No answer — stop: without a fact about the branch the rule cannot
    be checked."""
    import subprocess
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run(["git", "-C", workdir] + list(args), capture_output=True, text=True, timeout=15, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        raise Stop(T("branch mode: git did not answer ({err}) — cannot check the branch, stop.",
                     err=type(e).__name__))
    return p.returncode, p.stdout


def git_branch(workdir):
    """The current branch; "" — HEAD is not on a branch."""
    rc, out = git_out(workdir, "symbolic-ref", "--short", "-q", "HEAD")
    if rc not in (0, 1):
        raise Stop(T("branch mode: «{dir}» is not a git repository or HEAD cannot be read, stop.", dir=workdir))
    return out.strip()


def git_dirty(workdir):
    rc, out = git_out(workdir, "status", "--porcelain", "--untracked-files=no")
    if rc != 0:
        raise Stop(T("branch mode: git status did not answer — cannot check that the tree is clean, stop."))
    return bool(out.strip())


def work_name_ok(name, cfg):
    return name.startswith(cfg["prefix"]) and bool(BRANCH_TAIL.fullmatch(name[len(cfg["prefix"]):])) \
        and ".." not in name


def flag_value(opts, names):
    """The value of an option from names: "-b name" or "--option=name". No option — None."""
    for i, a in enumerate(opts):
        if a in names:
            return opts[i + 1] if i + 1 < len(opts) else ""
        for n in names:
            if n.startswith("--") and a.startswith(n + "="):
                return a.split("=", 1)[1]
    return None


def check_branches(sub, opts, pos, pre, workdir, cfg, state):
    """Branch rules for the Coder window. pre — git options before the subcommand (-C, -c …)."""
    main, prefix = cfg["main"], cfg["prefix"]
    for i, a in enumerate(pre):
        if a.startswith(("--git-dir", "--work-tree", "--namespace", "--exec-path")):
            raise Stop(T("git {opt} — replaces the repository; in branch mode only a plain git call.", opt=a))
        if a == "-c" and i + 1 < len(pre) and pre[i + 1].lower().startswith("alias."):
            raise Stop(T("git -c alias.… — a command under another name; forbidden in branch mode."))
    guarded = {"commit", "merge", "rebase", "pull", "push", "reset", "branch", "checkout", "switch", "update-ref",
               "symbolic-ref", "worktree", "cherry-pick", "am"}
    if sub not in guarded:
        return
    if state.get("branch_changed"):
        raise Stop(T("git {sub} after a branch switch in the same command — the hook sees the branch only before "
                     "the run. Switch the branch in a separate command.", sub=sub))
    if sub in ("rebase", "pull"):
        raise Stop(T("git {sub} — rewrites or merges history past the check. Into the main branch — only "
                     "git merge --ff-only {prefix}[topic] on the human's word.", sub=sub, prefix=prefix))
    if sub == "update-ref" or sub == "symbolic-ref" and len(pos) > 1:
        raise Stop(T("git {sub} — moving branches directly is forbidden.", sub=sub))
    if sub == "worktree" and pos[:1] and pos[0] != "list":
        raise Stop(T("git worktree — a second working copy bypasses the «one topic at a time» rule."))
    cur = git_branch(workdir)

    if sub in ("cherry-pick", "am") and cur == main:
        raise Stop(T("git {sub} on the main branch «{main}» — commits get there only by merging a task branch.",
                     sub=sub, main=main))

    if sub == "commit":
        if cur == main:
            if any(a == "--amend" for a in opts):
                raise Stop(T("git commit --amend on the main branch «{main}» — rewrites an accepted commit.",
                             main=main))
            rc, out = git_out(workdir, "diff", "--cached", "--name-only", "-z")
            rc2, top = git_out(workdir, "rev-parse", "--show-toplevel")
            if rc != 0 or rc2 != 0:
                raise Stop(T("branch mode: could not read the git index, stop."))
            names = [x for x in out.split("\0") if x]
            wide = any(a in ("--all", "--include", "--only", "--interactive", "--patch") or
                       re.fullmatch(r"-[a-zA-Z]*[aiop][a-zA-Z]*", a) for a in opts)
            if wide:
                raise Stop(T("git commit with -a / -i / -o / -p on the main branch «{main}» — the commit's contents "
                             "are not visible in advance. First git add the files, then git commit as a separate "
                             "command.", main=main))
            if not names:
                raise Stop(T("git commit on the main branch «{main}»: the index is empty at check time. "
                             "git add and git commit — as separate commands (the hook checks the commit's "
                             "contents).", main=main))
            extra = [n for n in names
                     if not any(under(os.path.realpath(os.path.join(top.strip(), n)), a) for a in cfg["always"])]
            if extra:
                raise Stop(T("git commit on the main branch «{main}» — work only in a task branch {prefix}[topic]. "
                             "On the main branch only files from [coder] always may be committed; extra: {extra}.",
                             main=main, prefix=prefix, extra=", ".join(extra[:5])))
            return
        if cur and not work_name_ok(cur, cfg):
            raise Stop(T("git commit in branch «{cur}» — work only in a task branch {prefix}[topic].",
                         cur=cur, prefix=prefix))
        return

    if sub == "reset":
        if cur == main and pos and pos[0] != "HEAD":
            raise Stop(T("git reset to a commit on the main branch «{main}» — moves it past a merge.", main=main))
        return

    if sub == "merge":
        allowed = {"--ff-only", "-q", "--quiet", "--no-edit", "--stat", "--no-stat", "-n"}
        if "--ff-only" not in opts or any(a.startswith("-") and a not in allowed for a in opts):
            raise Stop(T("git merge — only «git merge --ff-only {prefix}[topic]», no other options.", prefix=prefix))
        if len(pos) != 1 or not work_name_ok(pos[0], cfg):
            raise Stop(T("git merge — one task branch {prefix}[topic] is merged; «{given}» does not fit.",
                         prefix=prefix, given=" ".join(pos)))
        if cur != main:
            raise Stop(T("git merge — only while on the main branch «{main}», now «{cur}».",
                         main=main, cur=cur or T("no branch")))
        if not (mark_alive(cfg["merge_mark"], state["session"], MERGE_TTL) or mark_ok(cfg, state["session"])):
            word = (cfg["words"].get("merge") or cfg["words"]["deploy"])[0]
            raise Stop(T("git merge — merge only after the human's word: a separate message «{word}» in this "
                         "session (the mark lives {min} min) or the deploy word.", word=word, min=MERGE_TTL // 60))
        return

    if sub == "push":
        if any(a in ("--all", "--tags", "--mirror", "--follow-tags", "--prune", "--branches") for a in opts):
            raise Stop(T("git push --all / --tags / --mirror — only the main or the current task branch is pushed."))
        refs = pos[1:]
        if not refs:
            refs = [cur]
        for r in refs:
            name = r[len("refs/heads/"):] if r.startswith("refs/heads/") else r
            if ":" in r or r == "tag" or r.startswith("refs/") and not r.startswith("refs/heads/") or name == "HEAD":
                raise Stop(T("git push «{ref}» — tags and custom refspecs are forbidden; only a branch name.", ref=r))
            if not name:
                raise Stop(T("git push without a branch (HEAD is not on a branch) — only the main or a task branch "
                             "is pushed."))
            if name != main and not (name == cur and work_name_ok(name, cfg)):
                raise Stop(T("git push «{name}» — only the main branch «{main}» or the current task branch.",
                             name=name, main=main))
        return

    if sub == "branch":
        if any(a in ("-D", "-f", "--force", "-M", "-C") or re.fullmatch(r"-[a-zA-Z]*[DfMC][a-zA-Z]*", a)
               for a in opts if not a.startswith("--") or a == "--force"):
            raise Stop(T("git branch -D / -f / -M / -C — forced branch operations are for the human only."))
        change = any(a in ("-d", "--delete", "-m", "--move", "-c", "--copy") or
                     re.fullmatch(r"-[a-zA-Z]*[dmc][a-zA-Z]*", a) for a in opts if a != "--contains")
        listing = any(a in ("-l", "--list", "-a", "-r", "-v", "-vv", "--all", "--remotes", "--show-current",
                            "--contains", "--merged", "--no-merged") or a.startswith(("--format", "--sort"))
                      for a in opts)
        if change:
            if main in pos:
                raise Stop(T("git branch: the main branch «{main}» must not be deleted, renamed or copied.", main=main))
            if not any(a in ("-d", "--delete") for a in opts) and not (pos and work_name_ok(pos[-1], cfg)):
                raise Stop(T("git branch: a new branch name — only {prefix}[topic] (Latin letters, digits, . _ -).",
                             prefix=prefix))
            return
        if pos and not listing:
            new_branch(pos[0], workdir, cfg)
        return

    if sub in ("checkout", "switch"):
        forced = flag_value(opts, ("-B", "-C", "--force-create"))
        if forced is not None:
            raise Stop(T("git {sub} -B / -C — forced re-creation of a branch is forbidden.", sub=sub))
        if any(a in ("--orphan", "--detach", "-d", "-f", "--force", "--discard-changes") for a in opts):
            raise Stop(T("git {sub} {opts} — only the human.", sub=sub,
                         opts=" ".join(a for a in opts if a.startswith("-"))))
        created = flag_value(opts, ("-b", "-c", "--create"))
        if created is None and not pos and "-" not in opts:
            return
        if git_dirty(workdir):
            raise Stop(T("git {sub} — switching branches with uncommitted changes is forbidden: first commit in "
                         "the task branch (or the human's decision).", sub=sub))
        if created is not None:
            new_branch(created, workdir, cfg)
        state["branch_changed"] = True


def new_branch(name, workdir, cfg):
    if not work_name_ok(name, cfg):
        raise Stop(T("new branch «{name}» — the name must be {prefix}[topic] (Latin letters, digits, . _ -, "
                     "no «..»).", name=name, prefix=cfg["prefix"]))
    rc, out = git_out(workdir, "for-each-ref", "--format=%(refname:short)", "refs/heads/")
    if rc != 0:
        raise Stop(T("branch mode: could not read the branch list, stop."))
    others = [b for b in out.split() if b.startswith(cfg["prefix"]) and b != name]
    if others:
        raise Stop(T("there is already a task branch «{other}» — one topic at a time: first a merge or the human's "
                     "decision.", other=others[0]))


def check_git(args, cwd, cfg, state):
    i, workdir = 0, cwd
    while i < len(args) and args[i].startswith("-"):  # git -C dir ..., git -c k=v ...
        if args[i] in ("-C", "-c") and i + 1 < len(args):
            if args[i] == "-C":
                workdir = check_path(args[i + 1], cwd, "git -C", cfg)
            i += 2
        else:
            i += 1
    rest = args[i:]
    sub, opts = (rest[0] if rest else ""), rest[1:]
    pos = nonflags(opts)
    if sub == "remote" and pos[:1] and pos[0] not in ("show", "get-url"):
        raise Stop(T("git remote {sub} — the link to the remote repository is set up only by the human.", sub=pos[0]))
    if sub == "config" and any(a in ("--global", "--system") for a in opts):
        raise Stop(T("git config --global/--system — changes settings outside the project, only the human."))
    if sub == "push":
        if any(a in ("-f", "--force", "--force-with-lease", "--mirror", "--delete", "-d") or
               a.startswith(("--force", "+")) or (a.startswith(":") and len(a) > 1) for a in opts):
            raise Stop(T("git push --force / +ref / branch deletion — never without the human."))
        if cfg["push"] == "never":
            raise Stop(T("git push — by project.config only the human publishes."))
        if cfg["push"] == "mark":
            need_mark("git push", cfg, state, deploy=False)
    if cfg["role"] == "coder" and under(workdir, cfg["root"]) and sub in GIT_TREE_WRITE and stand_held(cfg):
        raise Stop(T("git {sub} changes project files — {held}.", sub=sub, held=stand_held(cfg)))
    if cfg["role"] == "coder" and cfg["branches"] and under(workdir, cfg["root"]):
        check_branches(sub, opts, pos, args[:i], workdir, cfg, state)

    in_project = under(workdir, cfg["root"]) and not under(workdir, cfg["window"])
    if cfg["role"] == "spec" and (in_project or sub == "fetch"):
        if sub == "fetch" or sub == "pull":
            raise Stop(T("git {sub} — writes refs; the spec window compares origin with git ls-remote.", sub=sub))
        if any(a.startswith("--output") for a in opts):
            raise Stop(T("git --output — writes a file; the spec window is read-only."))
        if sub in GIT_READ:
            return
        if sub in GIT_READ_FLAGGED and git_read_only(sub, opts, pos):
            return
        raise Stop(T("git {sub} in the project — the spec window only reads git (log, show, diff, status, "
                     "ls-remote …).", sub=sub))

    if cfg["role"] == "coder":
        if sub == "reset" and "--hard" in opts or sub in ("revert", "restore") or \
                sub == "checkout" and ("--" in opts or "." in pos) or \
                sub == "clean" and any(re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*|--force", a) for a in opts) or \
                sub == "stash" and pos[:1] and pos[0] in ("drop", "clear"):
            raise Stop(T("git {sub} {opts} — rollback and loss of changes only on the human's word.",
                         sub=sub, opts=" ".join(opts[:2])))
        if sub == "commit" and any(a in ("--no-verify", "-n") or re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a)
                                   and not a.startswith("--") for a in opts):
            raise Stop(T("git commit --no-verify — do not skip pre-commit checks."))
        if sub == "apply" and not pos:
            raise Stop(T("git apply from a pipe — the paths are not visible; give the patch as a file so the hook "
                         "can check it against the plan."))
        if sub == "apply":
            for f in pos:
                check_patch_file(f, cwd, workdir, cfg)


def git_read_only(sub, opts, pos):
    flags = [a for a in opts if a.startswith("-")]
    if sub in ("branch", "tag"):
        bad = {"-d", "-D", "-m", "-M", "-c", "-C", "-f", "--force", "--delete", "--move", "--copy",
               "--set-upstream-to", "-u", "--unset-upstream", "--edit-description", "-a", "-s"}
        if sub == "branch":
            bad.discard("-a")
        listing = any(a in ("-l", "--list") for a in flags)
        return not any(a in bad or a.startswith("--set-upstream") for a in flags) and (not pos or listing)
    if sub == "config":
        return any(a in ("--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin") for a in flags)
    if sub == "remote":
        return not pos or pos[0] in ("show", "get-url")
    if sub == "reflog":
        return not pos or pos[0] == "show"
    if sub == "stash":
        return bool(pos) and pos[0] in ("list", "show")
    return False


def check_patch_file(f, cwd, workdir, cfg):
    p = check_path(f, cwd, "patch", cfg)
    text = read_file(p)
    if text is None:
        raise Stop(T("patch «{file}» cannot be read — not letting it through blind.", file=f))
    for m in re.finditer(r"^\+\+\+ (?:b/)?(\S+)", text, re.M):
        if m.group(1) != "/dev/null":
            check_path(os.path.join(workdir, m.group(1)), cwd, "patch", cfg, write=True)


def check_docker(cmd, args, cwd, cfg, state, redir_in):
    compose = cmd == "docker-compose" or args[:1] == ["compose"]
    a = args if cmd == "docker-compose" else args[1:] if args[:1] == ["compose"] else args
    a = [x for x in a if not x.startswith("-")] if compose else a
    sub = a[0] if a else ""
    rest = a[1:]
    what = f"{cmd} {'compose ' if compose and cmd != 'docker-compose' else ''}{sub}".strip()
    if compose:
        if sub in COMPOSE_READ:
            return
        if sub in COMPOSE_DEPLOY:
            return need_mark(what, cfg, state)
        if sub == "exec" and cfg["role"] == "coder":
            return
        if sub == "exec":
            return check_exec(rest, what, cwd, cfg, state, redir_in)
        raise Stop(T("{what} — containers are brought up and changed only by the human or a project script "
                     "(a stand — by its own script).", what=what))
    if sub in DOCKER_READ:
        if sub == "stats" and "--no-stream" not in rest:
            raise Stop(T("docker stats without --no-stream — it will not finish; add --no-stream."))
        return
    if sub == "exec":
        if cfg["role"] == "coder":
            return
        return check_exec(rest, what, cwd, cfg, state, redir_in)
    if sub in DOCKER_DEPLOY:
        return need_mark(what, cfg, state)
    if cfg["role"] == "coder":
        if sub == "builder" and rest[:1] == ["prune"]:
            return
        if sub == "image" and rest[:1] == ["prune"] and not any(x in ("-a", "--all") for x in rest):
            return
        if sub == "build":
            tags = [rest[i + 1] for i, x in enumerate(rest[:-1]) if x in ("-t", "--tag")] + \
                   [x.split("=", 1)[1] for x in rest if x.startswith("--tag=")]
            prod = cfg["container"]
            if any(t.endswith(":latest") or ":" not in t or (prod and prod in t) for t in tags):
                raise Stop(T("docker build with the production tag — the next up will take an unchecked image; "
                             "use a stand tag or no -t."))
            return
    raise Stop(T("{what} — removing and starting containers, images, volumes — only the human or a project script.",
                 what=what))


def check_exec(rest, what, cwd, cfg, state, redir_in):
    """docker exec in the spec window: inside — read-only."""
    inner = " ".join(rest)
    if state["heredoc"]:
        raise Stop(T("{what} with a heredoc — it is not visible what will run; give the script as a file through "
                     "«< file».", what=what))
    if re.search(r"\b(rm|mv|cp|sqlite3|tee|truncate|dd|chmod|chown|psql|mysql)\b|>", inner):
        raise Stop(T("{what}: a write command inside — the spec window is read-only.", what=what))
    for f in redir_in:
        text = read_file(norm(f, cwd))
        if text is None:
            raise Stop(T("{what}: file «{file}» cannot be read — not letting it through blind.", what=what, file=f))
        check_code(text, f"{what} < {f}", cwd, cfg)
    if re.search(r"\bpython", inner) and not redir_in:
        check_db_text(inner, what)


def check_segment(seg, state, depth, cfg):
    cwd = state["cwd"]
    words = list(seg)
    via_xargs = False
    git_env = None
    while words and (words[0] in SKIP_WORDS or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0])
                     or re.fullmatch(r"\d+[smhd]?", words[0])):
        via_xargs = via_xargs or words[0] == "xargs"
        if words[0].startswith("GIT_") and "=" in words[0]:
            git_env = words[0].split("=", 1)[0]
        words = words[1:]
        while via_xargs and words and words[0].startswith("-"):  # xargs flags
            words = words[1:]
    if not words:
        return

    # redirects: > file — a write, < file — a read; 2>&1 — not a write
    args, redir_in, i = [], [], 1
    while i < len(words):
        w = words[i]
        if w.isdigit() and i + 1 < len(words) and words[i + 1] in REDIR_WRITE | {">&", "<&", "<"}:
            i += 1  # "2" in 2>file — a stream number, not a path
        elif w in REDIR_WRITE and i + 1 < len(words):
            check_path(words[i + 1], cwd, T("redirect >"), cfg, write=True)
            i += 2
        elif w in (">&", "<&") and i + 1 < len(words):
            i += 2
        elif w == "<" and i + 1 < len(words):
            check_path(words[i + 1], cwd, T("redirect <"), cfg)
            redir_in.append(words[i + 1])
            i += 2
        elif w in ("<<", "<<-", "<<<") and i + 1 < len(words):
            i += 2
        else:
            args.append(w)
            i += 1
    cmd = os.path.basename(words[0])
    files = nonflags(args)

    # the installer — only in setup mode (no config) or by the human: a repeated setup by the window — stop
    for w in [words[0]] + files:
        if "/" in w or w.endswith("install.sh"):
            if os.path.realpath(norm(w, cwd)) in (os.path.realpath(INSTALLER), os.path.realpath(INSTALLER_ROOT)):
                raise Stop(T("the xursa-two-windows installer — only at first setup (/xursa-two-windows:start) or by "
                             "the human; the window is already set up."))

    if via_xargs and cmd in WRITE_CMDS:
        raise Stop(T("xargs {cmd} — the hook cannot see the paths; list the files explicitly.", cmd=cmd))

    # every argument that looks like a path — check it for reading
    for a in args:
        if a.startswith("-") and "=" in a:
            a = a.split("=", 1)[1]
        elif a.startswith("-"):
            continue
        if cmd == "dd" and a.startswith("of="):
            check_path(a[3:], cwd, "dd of=", cfg, write=True)
            continue
        if "/" in a or a in ("..", "~") or a.startswith(("~", "$")) or os.path.lexists(norm(a, cwd)):
            if cmd == "rsync" and re.match(r"^[^/]*:", a):
                continue
            p = check_path(a, cwd, cmd, cfg)
            recursive = cmd in RECURSIVE or (cmd in ("grep", "egrep", "ls", "cp", "chmod", "chown", "rm")
                                             and any(x.startswith("-") and x[1:2] != "-" and ("r" in x or "R" in x)
                                                     for x in args))
            if recursive and is_ancestor_of_lock(p, cfg):
                raise Stop(T("{cmd} over «{path}» would walk into forbidden folders — search in the window folder "
                             "or the project.", cmd=cmd, path=a))

    # writes to files
    target_dir = next((args[i + 1] for i, x in enumerate(args[:-1]) if x in ("-t", "--target-directory")), None)
    if cmd in WRITE_ALL:
        for f in (files[1:] if cmd in ("chmod", "chown", "chgrp") else files):
            check_path(f, cwd, cmd, cfg, write=True)
    elif cmd in WRITE_LAST and (files or target_dir):
        if cmd == "rsync" and any(re.match(r"^[^/]*:", f) for f in files):
            raise Stop(T("rsync to another server — only the human."))
        check_path(target_dir or files[-1], cwd, cmd, cfg, write=True)
    elif cmd in ("sed", "perl") and any(re.fullmatch(r"-[A-Za-z]*i.*|--in-place.*", a) for a in args) or \
            cmd in ("awk", "gawk") and "inplace" in args:
        for f in files:
            if os.path.exists(norm(f, cwd)):
                check_path(f, cwd, f"{cmd} -i", cfg, write=True)
    elif cmd == "patch":
        if cfg["role"] == "spec":
            check_path(cwd, cwd, "patch", cfg, write=True)
        pf = next((args[i + 1] for i, x in enumerate(args[:-1]) if x in ("-i", "--input")), None) or \
            (redir_in[0] if redir_in else None)
        if not pf:
            raise Stop(T("patch from a pipe — the paths are not visible; give the patch as a file (-i file)."))
        check_patch_file(pf, cwd, cwd, cfg)
    elif cmd == "find" and any(a in ("-delete", "-exec", "-execdir", "-ok", "-fprint") for a in args):
        execd = [args[i + 1] for i, x in enumerate(args[:-1]) if x in ("-exec", "-execdir", "-ok")]
        if "-delete" in args or "-fprint" in args or any(os.path.basename(e) in WRITE_CMDS for e in execd):
            for f in [x for x in files if "/" in x or x in (".", "..")][:1] or ["."]:
                check_path(f, cwd, T("find with a write"), cfg, write=True)

    # commands
    if cmd == "cd":
        target = norm(args[0], cwd) if args else os.path.realpath(os.path.expanduser("~"))
        r = why_no_read(target, cfg)
        if r or is_ancestor_of_lock(target, cfg):
            raise Stop(T("cd «{dir}» — {r}.", dir=args[0] if args else "~",
                         r=r or T("it is above the window folder and the project")))
        state["cwd"] = target
    elif cmd in NO_NET:
        raise Stop(T("{cmd} — outside connections and GitHub are for the human only.", cmd=cmd))
    elif cmd in ("curl", "wget"):
        if cfg["role"] == "spec" and (any(CURL_UPLOAD.match(a) for a in args) or any(
                a in ("-X", "--request") and i + 1 < len(args) and args[i + 1].upper() != "GET"
                for i, a in enumerate(args)) or any(re.fullmatch(r"-X(?!GET).+|--request=(?!GET).+", a)
                                                   for a in args)):
            raise Stop(T("{cmd} with data upload — the spec window may only GET.", cmd=cmd))
        out = [args[i + 1] for i, a in enumerate(args[:-1]) if a in ("-o", "--output", "-O", "--output-document")
               and not (cmd == "curl" and a == "-O")]
        out += [a.split("=", 1)[1] for a in args if a.startswith(("--output=", "--output-document="))]
        if cmd == "wget" and not out and not any(re.fullmatch(r"-q?O-|-O", a) for a in args):
            check_path(cwd, cwd, T("wget without -O -"), cfg, write=True)
        for o in out:
            if o != "-":
                check_path(o, cwd, f"{cmd} -o", cfg, write=True)
    elif cmd == "git":
        if git_env:
            raise Stop(T("{var}=… git — the variable replaces the repository or git's behaviour; only a plain "
                         "git call.", var=git_env))
        check_git(args, cwd, cfg, state)
    elif cmd in ("docker", "podman", "docker-compose"):
        check_docker(cmd, args, cwd, cfg, state, redir_in)
    elif cmd == "kubectl":
        if not args or args[0] not in KUBE_READ:
            raise Stop(T("kubectl — only the human may change the cluster (the window may: get, describe, logs)."))
    elif cmd in SYSTEM_STOP:
        sub = files[:1] or args[:1]
        if not sub or sub[0] not in SYSTEM_READ.get(cmd, set()):
            raise Stop(T("{cmd} {arg} — the system and deploy are for the human only.",
                         cmd=cmd, arg=" ".join(args[:1])))
    elif cmd == "crontab" and args != ["-l"]:
        raise Stop(T("crontab — only the human may change the schedule (the window may: crontab -l)."))
    elif cmd in ("sqlite3", "psql", "mysql") and cfg["role"] == "spec":
        raise Stop(T("{cmd} directly on the database — the spec window may only use code with "
                     "PRAGMA query_only=ON.", cmd=cmd))

    if SCRIPT_RUNNERS.fullmatch(cmd):
        check_runner(cmd, args, files, cwd, cfg, depth, redir_in, state["session"])


def check_runner(cmd, args, files, cwd, cfg, depth, redir_in, session):
    mods = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "-m"]
    if any(m in ("py_compile", "compileall") for m in mods) or re.search(r"py_compile|compileall", " ".join(args)):
        raise Stop(T("py_compile/compileall — writes __pycache__ next to the code; check syntax with ast.parse "
                     "or node --check."))
    if cfg["role"] == "spec" and any(m in ("pytest", "pip", "venv", "ensurepip") for m in mods):
        raise Stop(T("python -m {mod} — writes into the project; the Coder window runs the tests, the spec window "
                     "gets its raw output.", mod=mods[0]))
    for flag in ("-c", "-e"):
        if flag in args and args.index(flag) + 1 < len(args):
            inner = args[args.index(flag) + 1]
            check_code(inner, f"{cmd} {flag}", cwd, cfg)
            if cmd in SHELLS and flag == "-c":
                check_command(inner, cwd, cfg, depth + 1, session)
            return
    for f in redir_in:
        text = read_file(norm(f, cwd))
        if text is None:
            raise Stop(T("{cmd} < «{file}» — the file cannot be read, not letting it through blind.", cmd=cmd, file=f))
        check_code(text, f"{cmd} < {f}", cwd, cfg)
    script = next((a for a in args if not a.startswith("-") and a not in mods), None)
    if script and script != "-":
        p = norm(script, cwd)
        if under(p, PLUGIN_ROOT):  # the hook's own tests hold examples of what is forbidden
            return
        text = read_file(p)
        if text is None:
            if cmd in SHELLS or os.path.exists(p):
                raise Stop(T("{cmd} {script} — the file cannot be read, not letting it through blind.",
                             cmd=cmd, script=script))
            return
        check_code(text, f"{cmd} {script}", cwd, cfg)
        if cmd in SHELLS:
            check_command(text, cwd, cfg, depth + 1, session, origin=p)


def check_command(cmd, cwd, cfg, depth=0, session="", origin=None):
    """origin — the script file whose text is being checked (None — the window's own command or bash -c)."""
    if depth > 3:
        raise Stop(T("bash -c is nested too deep — not letting it through blind."))
    if LOCK_CALL.search(cmd) and origin not in cfg["stand_scripts"]:
        raise Stop(T("lock.py lock / release / unlock — the stand lock is set and released only by the run script "
                     "([stand] scripts), by hand — only the human. The window may: lock.py state."))
    state = {"cwd": cwd, "session": session, "heredoc": False}
    for rx in cfg["deny"]:
        m = rx.search(cmd)
        if m:
            raise Stop(T("«{match}» — forbidden in project.config ([guard] deny).", match=m.group(0)))
    if cfg["deploy_cmd"] and cfg["deploy_cmd"] in cmd:
        need_mark(T("«{cmd}» (deploy from project.config)", cmd=cfg["deploy_cmd"]), cfg, state)
    for rx in cfg["deploy_match"]:
        if rx.search(cmd):
            need_mark(T("«{match}» (deploy by [deploy] match)", match=rx.search(cmd).group(0)), cfg, state)
    if PUBLISH.search(cmd):
        raise Stop(T("publishing a package — only the human."))
    if cfg["role"] == "spec" and INSTALL.search(cmd):
        raise Stop(T("«{match}» — the spec window does not need to install packages.",
                     match=INSTALL.search(cmd).group(0)))
    check_text(cmd, T("command"), cfg)
    body_cmd, bodies = split_heredocs(cmd)
    state["heredoc"] = bool(bodies)
    # a heredoc body is code only if an interpreter reads it (python - <<EOF); for cat > file it is data:
    # names and paths are checked, self-protection and database writes are not (the redirect > checks the target)
    runs_code = bool(re.search(r"\b(python[0-9.]*|node|perl|ruby|bash|sh|zsh|dash)\b[^|;&\n]*<<", body_cmd))
    for b in bodies:
        if runs_code:
            check_code(b, "heredoc", cwd, cfg)
        else:
            check_text(b, "heredoc", cfg)
    if bodies and re.search(r"\b(bash|sh|zsh|dash)\b[^|;&]*<<", body_cmd):
        for b in bodies:
            check_command(b, cwd, cfg, depth + 1, session)
    for seg in segments(tokenize(body_cmd)):
        check_segment(seg, state, depth, cfg)


# ---------- tools ----------

def check_message(inp, cfg):
    """SendMessage: the first line starts with a label. Without text — only an idle subscription
    (notify_when_idle)."""
    msg = inp.get("message")
    if not isinstance(msg, str) or not msg.strip():
        if inp.get("notify_when_idle") is True:
            return
        raise Stop(T("the message to the other window is empty — it needs text, and the first line starts with "
                     "a label."))
    if label_of(msg) is None:
        mine = LABELS.get(cfg["language"]) or LABELS["en"]
        raise Stop(T("the message to the other window has no label in the first line. Labels: {labels} — "
                     "one label at the very start, then the point in one line.", labels=" ".join(mine)))


def check_tool(tool, inp, cwd, cfg):
    if tool == "SendMessage":
        check_message(inp, cfg)
        return
    for f in PATH_FIELDS:
        v = inp.get(f)
        if v:
            p = check_path(v, cwd, tool, cfg, write=tool in WRITE_TOOLS)
            if tool in SEARCH_TOOLS and is_ancestor_of_lock(p, cfg):
                raise Stop(T("{cmd} over «{path}» would walk into forbidden folders — search in the window folder "
                             "or the project.", cmd=tool, path=v))
    pat = inp.get("pattern") or ""
    if tool == "Glob" and (pat.startswith(("/", "~", "$")) or ".." in pat):
        check_text(pat, "Glob", cfg)
        check_path(pat, cwd, "Glob", cfg)


def check_setup(tool, inp, window, session):
    """Setup mode (no project.config): let through EXACTLY one command — this plugin's installer for this window
    folder, and only after the human's "yes" (setup.mark from mark.py: the same session, not older than SETUP_TTL)."""
    hello = T("xursa-two-windows is not set up in this folder yet ({window}: no project.config). "
              "Type /xursa-two-windows:start — it walks you through the steps. Until it is set up, the guard stops "
              "every action of the window. {hint}", window=window, hint=uninstall_hint())
    # harmless for the interview: load the setup skill and ask the human a question
    if tool == "Skill" and (inp.get("skill") or "").split(":")[-1] == "setup":
        return
    if tool == "AskUserQuestion":
        return
    if tool != "Bash":
        raise Stop(hello)
    cmd = (inp.get("command") or "").strip()
    try:
        argv = shlex.split(cmd)
    except ValueError:
        raise Stop(hello)
    # the facts script (read-only) — exactly "bash [plugin]/setup/status.sh", no options
    if len(argv) == 2 and argv[0] == "bash" and os.path.realpath(argv[1]) == os.path.realpath(STATUS) \
            and not re.search(r"[;&|`$()<>\n]", cmd):
        return
    if len(argv) < 2 or argv[0] != "bash" or os.path.realpath(argv[1]) != os.path.realpath(INSTALLER):
        raise Stop(hello)
    if re.search(r"[;&|`$()<>\n]", cmd):
        raise Stop(T("setup mode: the installer — as one command, without ; & | ` $ ( ) < > and line breaks."))
    opts, rest = {}, argv[2:]
    if len(rest) % 2:
        raise Stop(T("setup mode: every installer option must have a value."))
    for k, v in zip(rest[::2], rest[1::2]):
        if k not in SETUP_KEYS:
            raise Stop(T("setup mode: option «{key}» is not allowed. Allowed: {keys}.",
                         key=k, keys=", ".join(sorted(SETUP_KEYS))))
        if k in opts:
            raise Stop(T("setup mode: option «{key}» is given twice.", key=k))
        opts[k] = v
    role = ROLE_ALIASES.get(opts.get("--role"), opts.get("--role"))
    if role == "coder":
        if "--window" in opts or os.path.realpath(opts.get("--project", "")) != window:
            raise Stop(T("setup mode: the Coder window is installed only into this folder — --project {window}.",
                         window=window))
    elif role == "spec":
        proj = os.path.realpath(opts.get("--project", ""))
        if os.path.realpath(opts.get("--window", "")) != window:
            raise Stop(T("setup mode: the spec window is installed only into this folder — --window {window}.",
                         window=window))
        if not os.path.isdir(proj) or under(window, proj) or under(proj, window):
            raise Stop(T("setup mode: --project — an existing project folder next to the spec window "
                         "(not inside it and not above it)."))
    else:
        raise Stop(T("setup mode: --role spec or --role coder."))
    try:
        with open(setup_mark_path(window), encoding="utf-8") as f:
            m = json.load(f)
        fresh = m.get("session_id") == session and 0 <= time.time() - float(m.get("time", 0)) < SETUP_TTL
    except (OSError, ValueError, TypeError, AttributeError):
        fresh = False
    if not fresh:
        raise Stop(T("setup mode: installation — only after the human's «yes» as a separate message in this window "
                     "(lives {min} min). Or the human runs the same line themselves through «!».",
                     min=SETUP_TTL // 60))


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name") or "Bash"
    inp = data.get("tool_input") or {}
    role = "?"
    try:
        try:
            cfg = load_config(os.environ)
        except NoConfig as e:
            role = T("setup")
            check_setup(tool, inp, e.window, data.get("session_id") or "")
            return 0
        role = cfg["role"]
        cwd = os.path.realpath(data.get("cwd") or cfg["window"])
        r = why_no_read(cwd, cfg)
        if r:
            raise Stop(T("the window is running in «{cwd}» — {r}. Start the window from its own folder.",
                         cwd=cwd, r=r))
        if tool == "Bash":
            check_command(inp.get("command", ""), cwd, cfg, session=data.get("session_id") or "")
        else:
            check_tool(tool, inp, cwd, cfg)
    except Stop as e:
        print(T("guard ({role} window): stopped — {msg}", role=role, msg=e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # an error of the hook itself = stop (both roles)
        print(T("guard: parse error, stopped ({err}). Rewrite the command more simply.",
                err=f"{type(e).__name__}: {e}"), file=sys.stderr)
        sys.exit(2)
