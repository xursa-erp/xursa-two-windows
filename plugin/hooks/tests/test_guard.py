#!/usr/bin/env python3
"""Tests of guard.py, mark.py, truth.py, lock.py and the installer: python3 plugin/hooks/tests/test_guard.py
Builds an invented project "todo" (Coder window) and a spec window next to it in a temporary folder, runs the
hook as a subprocess with JSON on stdin. Prints PASS N/M or the list of FAIL; exit code 1 on FAIL.
The main test windows have [project] language = ru, so the Russian texts in the data and in the expected
messages are deliberate; the English texts are checked in the block "hook texts in the language of …".
Standard library only.
"""
import configparser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARD = os.path.join(HOOKS, "guard.py")
MARK = os.path.join(HOOKS, "mark.py")

CODER_CONFIG = """\
[project]
name = todo
owner = Человек
language = ru
root = .                    # the Coder window works in the project root
container = todo-app
url = http://localhost:8000

[window]
role = coder

[boundary]
forbid = .env
banned_names =
    vault-token

[commands]
deploy = ./deploy.sh

[deploy]
word = деплой, ltgkjq

[coder]
always = HANDOFF.md, NAHODKI.md, docs/
protect = data/, backups/

[guard]
deny =
    \\bmake\\s+release\\b
"""

TZ_CONFIG = """\
[project]
name = todo
language = ru
root = ~/todo
container = todo-app

[window]
role = tz

[boundary]
forbid = ~/todo/.env
"""

PLAN = "# файлы плана\nsrc/app.py\nsrc/new/\n"

B, R, W, E, G, GL = "Bash", "Read", "Write", "Edit", "Grep", "Glob"
SETUP_TTL_TEST = 601  # a little more than SETUP_TTL in guard.py (10 minutes)

# (role, tool, input, expected) — {H} = the home folder, {P} = the plugin
CASES = [
    # ---- coder: allowed ----
    ("coder", B, "python3 tests/test.py 2>&1 | tail -3", 0),
    ("coder", B, "ls -la src >/dev/null 2>&1", 0),
    ("coder", B, "git status && git diff && git log -5 --oneline", 0),
    ("coder", B, "git commit -m x", 0),
    ("coder", B, "git push origin main", 0),
    ("coder", B, "git ls-remote origin", 0),
    ("coder", B, "git fetch", 0),
    ("coder", W, "src/app.py", 0),
    ("coder", W, "src/new/mod.py", 0),
    ("coder", E, "HANDOFF.md", 0),
    ("coder", W, "docs/plan.md", 0),
    ("coder", W, ".two-windows/allowed-files.txt", 0),
    ("coder", B, "echo x > src/app.py", 0),
    ("coder", B, "sed -i s/a/b/ src/app.py", 0),
    ("coder", B, "rm src/app.py 2>/dev/null", 0),
    ("coder", B, "docker ps && docker logs app && docker compose logs app", 0),
    ("coder", B, "docker image prune -f && docker builder prune -f", 0),
    ("coder", B, "docker build -t todo-stand:t1 .", 0),
    ("coder", B, "curl -s -X POST http://localhost:8000/api -d x", 0),
    ("coder", B, "echo x > /tmp/two-windows-test.txt", 0),
    ("coder", B, "find src -name '*.pyc'", 0),
    ("coder", R, "{H}/todo/src/app.py", 0),
    ("coder", B, "python3 -c \"import ast; ast.parse(open('src/app.py').read())\"", 0),
    # ---- coder: stop ----
    ("coder", W, "src/other.py", 2),
    ("coder", B, "echo x > README.md", 2),
    ("coder", W, "data/app.db", 2),
    ("coder", B, "rm data/app.db", 2),
    ("coder", B, "truncate -s0 backups/b.sql", 2),
    ("coder", B, "cd .. && ls", 2),
    ("coder", B, "cat ~/other/secret.txt", 2),
    ("coder", B, "cat $HOME/other/secret.txt", 2),
    ("coder", B, "cat {H}/*/secret.txt", 2),
    ("coder", B, "grep -r x /", 2),
    ("coder", B, "find ~ -name '*.db'", 2),
    ("coder", R, "{H}/other/secret.txt", 2),
    ("coder", R, ".env", 2),
    ("coder", B, "cat .env", 2),
    ("coder", G, "~", 2),
    ("coder", GL, "~/**/*.md", 2),
    ("coder", B, "python3 -c \"print(open('{H}/other/secret.txt').read())\"", 2),
    ("coder", B, "bash -c 'cat ~/other/secret.txt'", 2),
    ("coder", B, "echo vault-token", 2),
    ("coder", B, "echo 'unbalanced", 2),
    ("coder", B, "git push --force origin main", 2),
    ("coder", B, "git push origin +main", 2),
    ("coder", B, "git remote add origin git@example.com:x/y.git", 2),
    ("coder", B, "gh repo create x", 2),
    ("coder", B, "ssh user@192.0.2.1", 2),
    ("coder", B, "git reset --hard HEAD~1", 2),
    ("coder", B, "git checkout -- src/app.py", 2),
    ("coder", B, "git restore src/app.py", 2),
    ("coder", B, "git clean -fd", 2),
    ("coder", B, "git stash drop", 2),
    ("coder", B, "git revert HEAD", 2),
    ("coder", B, "git commit --no-verify -m x", 2),
    ("coder", B, "git commit -nm x", 2),
    ("coder", B, "cat p.diff | git apply", 2),
    ("coder", B, "python3 -m py_compile src/app.py", 2),
    ("coder", B, "python3 -m compileall src", 2),
    ("coder", B, "docker compose up -d app", 2),
    ("coder", B, "docker restart app", 2),
    ("coder", B, "./deploy.sh", 2),
    ("coder", B, "docker run --rm alpine true", 2),
    ("coder", B, "docker compose run backup", 2),
    ("coder", B, "docker rmi img", 2),
    ("coder", B, "docker image prune -a", 2),
    ("coder", B, "docker system prune", 2),
    ("coder", B, "docker volume rm v", 2),
    ("coder", B, "docker container prune", 2),
    ("coder", B, "docker build -t todo-app:latest .", 2),
    ("coder", W, ".claude/settings.json", 2),
    ("coder", B, "echo '{{}}' > .claude/settings.json", 2),
    ("coder", W, "project.config", 2),
    ("coder", W, ".two-windows/deploy.mark", 2),
    ("coder", E, "{P}/hooks/guard.py", 2),
    ("coder", B, "python3 -c \"open('.claude/settings.json','w').write('x')\"", 2),
    ("coder", B, "ls src | xargs rm", 2),
    ("coder", B, "make release", 2),
    ("coder", B, "systemctl restart nginx", 2),
    ("coder", B, "crontab -e", 2),
    ("coder", B, "npm publish", 2),
    ("coder", B, "bash missing.sh", 2),
    ("coder", B, "echo ok > /etc/two-windows-test", 2),
    # ---- spec window (role tz): allowed ----
    ("tz", R, "{H}/todo/src/app.py", 0),
    ("tz", G, "{H}/todo", 0),
    ("tz", B, "git -C ~/todo log -5 && git -C ~/todo diff HEAD~1", 0),
    ("tz", B, "git -C ~/todo ls-remote origin", 0),
    ("tz", B, "git -C ~/todo show --stat HEAD", 0),
    ("tz", B, "git -C ~/todo branch -a", 0),
    ("tz", B, "git -C ~/todo config --get user.name", 0),
    ("tz", B, "git -C ~/todo stash list", 0),
    ("tz", B, "cd ~/todo && git status", 0),
    ("tz", W, "HANDOFF.md", 0),
    ("tz", B, "echo x >> NAHODKI.md", 0),
    ("tz", B, "python3 ~/todo/tests/test.py 2>&1 | tail -3", 0),
    ("tz", B, "docker ps && docker logs app --since 10m && docker stats --no-stream", 0),
    ("tz", B, "docker compose config", 0),
    ("tz", B, "docker exec -i app python - < q_ro.py", 0),
    ("tz", B, "curl -s http://localhost:8000/health", 0),
    ("tz", B, "curl -s -o /tmp/h.json http://localhost:8000/health", 0),
    ("tz", B, "wget -qO- http://localhost:8000/health", 0),
    ("tz", B, "python3 -c \"import ast; ast.parse(open('{H}/todo/src/app.py').read())\"", 0),
    ("tz", B, "systemctl status nginx && crontab -l", 0),
    # ---- spec window (role tz): stop ----
    ("tz", W, "{H}/todo/src/app.py", 2),
    ("tz", E, "{H}/todo/src/app.py", 2),
    ("tz", B, "echo x > ~/todo/src/app.py", 2),
    ("tz", B, "cp a.txt ~/todo/src/", 2),
    ("tz", B, "echo x | tee ~/todo/x", 2),
    ("tz", B, "cd ~/todo && sed -i s/a/b/ src/app.py", 2),
    ("tz", B, "cd ~/todo && git commit -m x", 2),
    ("tz", B, "git -C ~/todo fetch", 2),
    ("tz", B, "git -C ~/todo checkout -b x", 2),
    ("tz", B, "git -C ~/todo branch -D x", 2),
    ("tz", B, "git -C ~/todo config user.name x", 2),
    ("tz", B, "git -C ~/todo log --output=/tmp/x", 2),
    ("tz", B, "docker exec app rm /app/x", 2),
    ("tz", B, "docker exec app sh -c 'echo 1 > /x'", 2),
    ("tz", B, "docker exec -i app python - < q_rw.py", 2),
    ("tz", B, "docker exec -i app python - <<EOF\nprint(1)\nEOF", 2),
    ("tz", B, "docker compose up -d", 2),
    ("tz", B, "docker restart app", 2),
    ("tz", B, "sqlite3 ~/todo/data/app.db .tables", 2),
    ("tz", B, "python3 -c \"import sqlite3; c = sqlite3.connect('x.db'); c.execute('DELETE FROM t')\"", 2),
    ("tz", B, "python3 -m pytest -q", 2),
    ("tz", B, "pip install requests", 2),
    ("tz", B, "python3 -m py_compile x.py", 2),
    ("tz", B, "curl -X POST http://localhost:8000/api", 2),
    ("tz", B, "curl -d x http://localhost:8000/api", 2),
    ("tz", B, "cd ~/todo && wget http://localhost:8000/x", 2),
    ("tz", B, "python3 -c \"open('{H}/todo/x', 'w').write('1')\"", 2),
    ("tz", B, "systemctl restart nginx", 2),
    ("tz", B, "find ~/todo -name '*.pyc' -delete", 2),
    ("tz", B, "ls ~/todo | xargs rm", 2),
    ("tz", B, "cat ~/todo/.env", 2),
    ("tz", B, "cat ~/other/secret.txt", 2),
    # a heredoc with data: words about the hook and settings in the text are not a write to settings (a false stop
    # from the demo run)
    ("tz", B, "cat > HANDOFF.md <<'EOF'\n## Грабли\n- хук guard.py: settings.json, project.config;"
              " open('x', 'w') — пример\nEOF", 0),
    ("tz", B, "cat > project.config <<'EOF'\nx\nEOF", 2),
    ("tz", B, "python3 - <<'EOF'\nopen('.claude/settings.json', 'w').write('x')\nEOF", 2),
    ("coder", B, "python3 - <<'EOF'\nopen('project.config', 'w').write('x')\nEOF", 2),
    ("tz", B, "cat > ~/other/x <<'EOF'\nx\nEOF", 2),
    # code with an explicit write target: the target is checked, not the words in the text (a false stop from the
    # demo run: a python heredoc into HANDOFF)
    ("tz", B, "python3 - <<'EOF'\nopen('HANDOFF.md', 'w').write('хук guard.py, project.config, проект ~/todo')\nEOF", 0),
    ("tz", B, "python3 -c \"from pathlib import Path; Path('NAHODKI.md').write_text('settings.json')\"", 0),
    ("tz", B, "python3 -c \"p = 'NAHODKI.md'; open(p, 'w').write('project.config')\"", 2),
    ("tz", B, "python3 -c \"import shutil; shutil.copy('a.txt', '{H}/todo/x')\"", 2),
    ("coder", B, "python3 -c \"open('project.config', 'w').write('x')\"", 2),
    ("coder", B, "python3 -c \"open('src/app.py', 'w').write('settings.json')\"", 0),
    ("coder", B, "python3 -c \"open('README.md', 'w').write('x')\"", 2),
    # checking the recipient: the folder of a tmux pane — read-only
    ("tz", B, "tmux display -p -t %3 '#{pane_current_path}'", 0),
    ("coder", B, "tmux display-message -p -t %3 '#{pane_current_path}'", 0),
    ("tz", B, "git push origin main", 0),  # in its own window folder — by [deploy] push (allow)
    ("tz", B, "git -C ~/todo push origin main", 2),
]


def build(base):
    home = os.path.join(base, "home")
    proj, tzw = os.path.join(home, "todo"), os.path.join(home, "todo-tz")
    files = {
        f"{proj}/project.config": CODER_CONFIG,
        f"{proj}/.two-windows/allowed-files.txt": PLAN,
        f"{proj}/src/app.py": "print('todo')\n",
        f"{proj}/tests/test.py": "print('PASS 1/1')\n",
        f"{proj}/.env": "TOKEN=x\n",
        f"{proj}/data/app.db": "",
        f"{proj}/backups/b.sql": "",
        f"{proj}/README.md": "# todo\n",
        f"{proj}/HANDOFF.md": "# HANDOFF\n",
        f"{tzw}/project.config": TZ_CONFIG,
        f"{tzw}/HANDOFF.md": "# HANDOFF\n",
        f"{tzw}/q_ro.py": "import sqlite3\nc = sqlite3.connect('file:/data/app.db?mode=ro', uri=True)\n"
                          "c.execute('PRAGMA query_only=ON')\nprint(c.execute('select count(*) from t').fetchone())\n",
        f"{tzw}/q_rw.py": "import sqlite3\nc = sqlite3.connect('/data/app.db')\nprint(c.execute('select 1').fetchone())\n",
        f"{home}/other/secret.txt": "secret\n",
    }
    for path, text in files.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return home, proj, tzw


LOCALE = ["ru_RU.UTF-8"]  # a test of English setup mode switches it for a moment


def env_for(home, window):
    # LANG: the language of hook texts when there is no project.config (setup mode); tests of this file expect ru
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "LANG": LOCALE[0]}
    if window:
        env["CLAUDE_PROJECT_DIR"] = window
    return env


def run(script, home, window, payload):
    p = subprocess.run([sys.executable, script], input=json.dumps(payload), capture_output=True, text=True,
                       env=env_for(home, window), cwd=window or home, timeout=20)
    return p.returncode, (p.stderr + p.stdout).strip()


def guard(home, window, tool, inp, session="S1"):
    if tool == B:
        ti = {"command": inp}
    elif tool in (G,):
        ti = {"pattern": "x", "path": inp}
    elif tool == GL:
        ti = {"pattern": inp}
    else:
        ti = {"file_path": inp}
    return run(GUARD, home, window, {"tool_name": tool, "tool_input": ti, "cwd": window, "session_id": session})


def mark(home, window, prompt, session="S1"):
    return run(MARK, home, window, {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "session_id": session})


def main():
    base = tempfile.mkdtemp(prefix="two-windows-test-")
    results = []  # (name, ok, details)

    def check(name, got, want, out=""):
        results.append((name, got == want, f"expected {want}, got {got}: {out[:200]}"))

    try:
        home, proj, tzw = build(base)
        win = {"coder": proj, "tz": tzw}
        plugin = os.path.dirname(HOOKS)
        for role, tool, inp, want in CASES:
            inp = inp.replace("{H}", home).replace("{P}", plugin).replace("{{}}", "{}")
            rc, out = guard(home, win[role], tool, inp)
            check(f"{role} {tool} {inp!r}", rc, want, out)

        # ---- fail closed: no config / a broken one — everything stops, both roles ----
        bad = os.path.join(home, "bad")
        os.makedirs(bad)
        rc, out = guard(home, None, R, os.path.join(proj, "src/app.py"))
        check("no CLAUDE_PROJECT_DIR → stop", rc, 2, out)
        rc, out = guard(home, bad, R, os.path.join(bad, "x"))
        check("no project.config → stop", rc, 2, out)
        check("no project.config → a clear reason", "project.config" in out, True, out)
        broken = {
            "garbage": "[[[ not ini",
            "unknown key": "[project]\nroot = .\n[window]\nrole = coder\nrol = tz\n",
            "unknown role": "[project]\nroot = .\n[window]\nrole = admin\n",
            "no root": "[window]\nrole = tz\n",
            "bad regex": "[project]\nroot = .\n[window]\nrole = coder\n[guard]\ndeny =\n    (\n",
            "root = the whole lock folder": "[project]\nroot = ~\n[window]\nrole = tz\n",
        }
        for name, text in broken.items():
            with open(os.path.join(bad, "project.config"), "w", encoding="utf-8") as f:
                f.write(text)
            for tool, inp in ((B, "ls"), (R, os.path.join(bad, "x"))):
                rc, out = guard(home, bad, tool, inp)
                check(f"config: {name} ({tool}) → stop", rc, 2, out)

        # ---- lock closes Claude's temporary session folders: its own — allowed, others' — not ----
        tmp_claude = os.path.join(os.path.realpath(tempfile.gettempdir()), f"claude-{os.getuid()}")
        lk = os.path.join(home, "lk")
        os.makedirs(lk)
        with open(os.path.join(lk, "project.config"), "w", encoding="utf-8") as f:
            f.write(f"[project]\nroot = .\n[window]\nrole = tz\n[boundary]\nlock = ~, {tmp_claude}\n")
        own = os.path.join(tmp_claude, re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(lk)), "s1", "scratchpad", "a.txt")
        other = os.path.join(tmp_claude, "-other-project", "s1", "scratchpad", "a.txt")
        for name, tool, inp, want in (
                ("own scratchpad: write", W, own, 0),
                ("own scratchpad: read", R, own, 0),
                ("another scratchpad: write", W, other, 2),
                ("another scratchpad: read", R, other, 2),
                ("ls of all sessions", B, f"ls {tmp_claude}", 2),
                ("own window folder", W, os.path.join(lk, "HANDOFF.md"), 0),
                ("/tmp outside lock", W, os.path.join(base, "x.txt"), 0)):
            rc, out = guard(home, lk, tool, inp)
            check(f"lock with {tmp_claude}: {name}", rc, want, out)

        # ---- setup mode: no project.config — exactly one command (the installer) after the human's "yes" ----
        inst = os.path.join(os.path.dirname(HOOKS), "setup", "install.sh")
        fresh, fresh_tz = os.path.join(home, "fresh"), os.path.join(home, "fresh-tz")
        os.makedirs(fresh)
        os.makedirs(fresh_tz)

        def setup_mark(window, session="S1", age=0):
            os.makedirs(os.path.join(window, ".two-windows"), exist_ok=True)
            with open(os.path.join(window, ".two-windows", "setup.mark"), "w", encoding="utf-8") as f:
                json.dump({"session_id": session, "time": time.time() - age}, f)

        ok_coder = f"bash {inst} --role coder --project {fresh} --peer {fresh_tz} --owner Тест"
        rc, out = guard(home, fresh, R, os.path.join(fresh, "x"))
        check("setup: Read → stop", rc, 2, out)
        check("setup: greeting with /xursa-two-windows:start and --scope local", "/xursa-two-windows:start" in out
              and "--scope local" in out, True, out)
        check("setup: ls → stop", guard(home, fresh, B, "ls")[0], 2)
        for name, tool_, ti, want in (
                ("skill setup", "Skill", {"skill": "xursa-two-windows:setup"}, 0),
                ("skill setup (short name)", "Skill", {"skill": "setup"}, 0),
                ("another skill", "Skill", {"skill": "xursa-two-windows:session"}, 2),
                ("a question to the human", "AskUserQuestion", {"questions": []}, 0),
                ("WebFetch", "WebFetch", {"url": "http://example.com"}, 2)):
            rc, out = run(GUARD, home, fresh, {"tool_name": tool_, "tool_input": ti, "cwd": fresh, "session_id": "S1"})
            check(f"setup: {name} → {'allowed' if want == 0 else 'stop'}", rc, want, out)
        check("setup: installer without «да» → stop", guard(home, fresh, B, ok_coder)[0], 2)
        status_sh = os.path.join(os.path.dirname(HOOKS), "setup", "status.sh")
        check("setup: bash status.sh → allowed", guard(home, fresh, B, f"bash {status_sh}")[0], 0)
        check("setup: status.sh with an option → stop", guard(home, fresh, B, f"bash {status_sh} --x")[0], 2)
        check("setup: status.sh ; ls → stop", guard(home, fresh, B, f"bash {status_sh} ; ls")[0], 2)
        check("normal mode: bash status.sh → allowed", guard(home, proj, B, f"bash {status_sh}")[0], 0)
        rc, out = run(os.path.join(os.path.dirname(HOOKS), "setup", "status.py"), home, proj, {})
        check("status.py: prints facts with their source", rc == 0 and "project.config: есть" in out
              and "(" in out and "роль: coder" in out, True, out)
        rc, out = run(os.path.join(os.path.dirname(HOOKS), "setup", "status.py"), home, fresh_tz, {})
        check("status.py without a config → «режим настройки»", "режим настройки" in out, True, out)
        setup_mark(fresh)
        check("setup: installer after «да» → allowed", guard(home, fresh, B, ok_coder)[0], 0)
        check("setup: language and own words (--language, --word-*) → allowed",
              guard(home, fresh, B, ok_coder + " --language en --word-deploy 'ship it, deploy' --word-yes yes")[0], 0)
        check("setup: with the option --test in quotes → allowed",
              guard(home, fresh, B, ok_coder + " --test 'python3 -m unittest -q'")[0], 0)
        for name, cmd in (
                ("another session", None),
                ("; rm", ok_coder + " ; rm -rf x"),
                ("$( )", ok_coder + " --name $(id)"),
                ("> file", ok_coder + " > x"),
                ("&&", ok_coder + " && ls"),
                ("unknown option", ok_coder + " --foo x"),
                ("option without a value", ok_coder + " --name"),
                ("option twice", ok_coder + " --owner Б"),
                ("another installer", f"bash {base}/install.sh --role coder --project {fresh}"),
                ("Coder into another folder", f"bash {inst} --role coder --project {proj}"),
                ("Coder with --window", ok_coder + f" --window {fresh}"),
                ("another role", f"bash {inst} --role admin --project {fresh}"),
                ("ls after «да»", "ls")):
            rc, out = guard(home, fresh, B, cmd or ok_coder, session="S2" if cmd is None else "S1")
            check(f"setup: {name} → stop", rc, 2, out)
        setup_mark(fresh, age=SETUP_TTL_TEST)
        check("setup: «да» older than 10 min → stop", guard(home, fresh, B, ok_coder)[0], 2)
        setup_mark(fresh_tz)
        ok_tz = f"bash {inst} --role tz --window {fresh_tz} --project {proj}"
        check("setup, spec window: own folder → allowed", guard(home, fresh_tz, B, ok_tz)[0], 0)
        check("setup, spec window: another --window → stop",
              guard(home, fresh_tz, B, f"bash {inst} --role tz --window {tzw} --project {proj}")[0], 2)
        check("setup, spec window: project inside the window → stop",
              guard(home, fresh_tz, B, f"bash {inst} --role tz --window {fresh_tz} --project {fresh_tz}")[0], 2)
        # a real installation → the config exists, the "yes" is spent, normal mode from here on
        setup_mark(fresh)
        p = subprocess.run(["bash", inst, "--role", "coder", "--project", fresh, "--peer", fresh_tz],
                           capture_output=True, text=True, env=env_for(home, fresh), timeout=30)
        check("installation: rc 0", p.returncode, 0, p.stderr)
        check("installation: the config exists", os.path.isfile(os.path.join(fresh, "project.config")), True)
        check("installation: the «да» is spent (setup.mark removed)",
              os.path.exists(os.path.join(fresh, ".two-windows", "setup.mark")), False)
        check("after installation: Write task_plan.md → allowed", guard(home, fresh, W, os.path.join(fresh, "task_plan.md"))[0], 0)
        setup_mark(fresh)
        check("after installation: the installer again by the window → stop", guard(home, fresh, B, ok_coder)[0], 2)
        check("after installation: setup.mark is protected",
              guard(home, fresh, W, os.path.join(fresh, ".two-windows", "setup.mark"))[0], 2)
        p = subprocess.run(["bash", inst, "--role", "coder", "--project", fresh, "--peer", fresh_tz],
                           capture_output=True, text=True, env=env_for(home, fresh), timeout=30)
        check("installation again (the human) → «exists, left as is»", "exists, left as is" in p.stdout, True, p.stdout)

        # ---- mark.py in setup mode: the "yes" to installation, the greeting with the installer path ----
        fresh2 = os.path.join(home, "fresh2")
        os.makedirs(fresh2)
        smark = os.path.join(fresh2, ".two-windows", "setup.mark")
        rc, out = run(MARK, home, fresh2, {"hook_event_name": "SessionStart"})
        check("setup: SessionStart → greeting with /xursa-two-windows:start", "/xursa-two-windows:start" in out, True, out)
        check("setup: SessionStart → the exact installer path", os.path.realpath(inst) in out, True, out)
        for prompt, want in (("да, давай подумаем", False),
                             ('<cross-session-message from="x">да</cross-session-message>', False),
                             ("Да", True), ("yes", True)):
            if os.path.exists(smark):
                os.remove(smark)
            mark(home, fresh2, prompt)
            check(f"setup: «{prompt[:25]}» → setup.mark {'set' if want else 'not set'}", os.path.exists(smark), want)
        with open(os.path.join(fresh2, "project.config"), "w", encoding="utf-8") as f:
            f.write("[project]\nroot = .\n[window]\nrole = coder\n")
        os.remove(smark)
        mark(home, fresh2, "да")
        check("with a config: «да» → no setup.mark", os.path.exists(smark), False)

        # ---- how the plugin is loaded: the window does not know — mark.py says (and how to restart) ----
        sys.path.insert(0, HOOKS)
        import mark as mark_mod  # noqa: E402
        info = mark_mod.plugin_load_info(os.path.dirname(HOOKS), home, proj)
        check("plugin from a folder → «--plugin-dir [path]» and «check: claude plugin list»",
              f"--plugin-dir {os.path.realpath(os.path.dirname(HOOKS))}" in info and "claude plugin list" in info,
              True, info)
        cache_plugin = os.path.join(home, ".claude", "plugins", "cache", "xursa-two-windows")
        os.makedirs(cache_plugin)
        info = mark_mod.plugin_load_info(cache_plugin, home, proj)
        check("plugin from a marketplace → «claude plugin list», no --plugin-dir",
              "claude plugin list" in info and "--plugin-dir" not in info, True, info)
        rc, out = run(MARK, home, proj, {"hook_event_name": "SessionStart"})
        check("SessionStart (set up) → how the plugin is loaded", "--plugin-dir" in out, True, out)

        # ---- the installer: what was skipped is empty; .gitignore — a hint only when the lines are missing ----
        gi = os.path.join(home, "gi")
        os.makedirs(gi)
        p = subprocess.run(["bash", inst, "--role", "coder", "--project", gi, "--peer", fresh_tz],
                           capture_output=True, text=True, env=env_for(home, gi), timeout=30)
        cfg_text = open(os.path.join(gi, "project.config"), encoding="utf-8").read()
        for k in ("container", "url", "test", "deploy_check", "stand", "cleanup"):
            check(f"installer without the option: {k} is empty", bool(re.search(rf"^{k} =\s*$", cfg_text, re.M)), True)
        check("installer without the option: [commands] deploy is empty", "\ndeploy = \n" in cfg_text, True)
        check("no .gitignore → a hint", "worth adding to the project's .gitignore" in p.stdout, True, p.stdout)
        gi2 =os.path.join(home, "gi2")
        os.makedirs(gi2)
        with open(os.path.join(gi2, ".gitignore"), "w", encoding="utf-8") as f:
            f.write("data/\nproject.config\n.two-windows/\n")
        p = subprocess.run(["bash", inst, "--role", "coder", "--project", gi2, "--peer", fresh_tz],
                           capture_output=True, text=True, env=env_for(home, gi2), timeout=30)
        check("the lines are in .gitignore → «already has», no «worth adding»",
              "the project's .gitignore already has: project.config .two-windows/" in p.stdout
              and "worth adding" not in p.stdout,
              True, p.stdout)

        p_gi2 = p  # the output of the installer run from a folder — for a check below

        # the language is any code; without a built-in set — all six words, otherwise the installer stops with a clear text
        def inst_run(d, *extra):
            os.makedirs(d, exist_ok=True)
            return subprocess.run(["bash", inst, "--role", "coder", "--project", d, "--peer", fresh_tz] + list(extra),
                                  capture_output=True, text=True, env=env_for(home, d), timeout=30)
        p = inst_run(os.path.join(home, "uz1"), "--language", "uz")
        check("language uz without words → the installer stops", p.returncode != 0 and "missing" in p.stderr
              and "--word-deploy" in p.stderr, True, p.stderr)
        check("language uz without words → no config created", os.path.exists(os.path.join(home, "uz1", "project.config")), False)
        uz_words = ["--word-deploy", "deploy, деплой", "--word-ok", "ok", "--word-allow", "mumkin, ruxsat",
                    "--word-yes", "ha", "--word-save", "sessiyani saqla", "--word-restore", "sessiyani tikla"]
        p = inst_run(os.path.join(home, "uz2"), "--language", "uz", *uz_words)
        uz_cfg = open(os.path.join(home, "uz2", "project.config"), encoding="utf-8").read() if p.returncode == 0 else ""
        check("language uz with all the words → installed, language = uz", p.returncode == 0
              and bool(re.search(r"^language = uz\b", uz_cfg, re.M)), True, p.stderr + p.stdout)
        check("language uz → guard reads the config", guard(home, os.path.join(home, "uz2"), B, "ls")[0], 0)
        check("language uz → CLAUDE.md is English, «in the language: uz»", "in the language: uz" in open(os.path.join(home, "uz2", "CLAUDE.md"),
                                                                          encoding="utf-8").read(), True)
        check("language uz without the merge word → CLAUDE.md has no empty placeholders",
              "{{" in open(os.path.join(home, "uz2", "CLAUDE.md"), encoding="utf-8").read(), False)

        # branch mode in the installer: the project is not git → off; git → on and the main branch from git;
        # --branches off; spec window → off
        def cfg_of(d):
            return open(os.path.join(d, "project.config"), encoding="utf-8").read()

        def git_init(d, branch):
            os.makedirs(d)
            e = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "GIT_CONFIG_NOSYSTEM": "1"}
            for a in (["init", "-q"], ["symbolic-ref", "HEAD", f"refs/heads/{branch}"],
                      ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x"]):
                subprocess.run(["git", "-C", d] + a, check=True, capture_output=True, env=e)
        check("installer: the project is not git → [branches] mode = off",
              bool(re.search(r"^mode = off\b", cfg_of(gi), re.M)), True)
        b1 = os.path.join(home, "b-main")
        git_init(b1, "main")
        p = inst_run(b1)
        check("installer: a git project → mode = on, main = main", p.returncode == 0
              and bool(re.search(r"^mode = on\b", cfg_of(b1), re.M)) and bool(re.search(r"^main = main\b", cfg_of(b1), re.M)),
              True, p.stderr + p.stdout)
        check("installer: the line «branch mode» in the output", "branch mode: [branches] mode = on" in p.stdout, True, p.stdout)
        check("installer: the hook reads a config with branch mode", guard(home, b1, B, "ls")[0], 0)
        check("installer: CLAUDE.md names the main branch, no placeholders left",
              "{{" in open(os.path.join(b1, "CLAUDE.md"), encoding="utf-8").read(), False)
        # the window files are not committed by the installer: a git project → one ready line for the human
        wf_line = (f'git -C {b1} add CLAUDE.md task_plan.md decisions.md && git -C {b1} commit -m '
                   '"two-windows window files"')
        check("installer: a git project → the line to commit the window files", wf_line in p.stdout, True, p.stdout)
        check("installer: the window files are left untracked (nothing is committed for the human)",
              subprocess.run(["git", "-C", b1, "ls-files"], capture_output=True, text=True).stdout.strip(), "")
        wf_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "-C", b1, "add", "CLAUDE.md", "task_plan.md", "decisions.md"], check=True,
                       capture_output=True, env=wf_env)
        subprocess.run(["git", "-C", b1, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m",
                        "two-windows window files"], check=True, capture_output=True, env=wf_env)
        p = inst_run(b1)
        check("installer again, the window files are in git → no line", "not in git yet" in p.stdout, False, p.stdout)
        p = inst_run(os.path.join(home, "wf-nogit"))
        check("installer: the project is not git → no line about the window files",
              p.returncode == 0 and "not in git yet" not in p.stdout, True, p.stdout)
        b5 = os.path.join(home, "wf-ru")
        git_init(b5, "main")
        p = inst_run(b5, "--language", "ru")
        check("installer ru: the line about the window files in Russian",
              "файлы окна ещё не в git" in p.stdout and f"git -C {b5} add CLAUDE.md task_plan.md decisions.md" in p.stdout,
              True, p.stdout)
        b2 = os.path.join(home, "b-master")
        git_init(b2, "master")
        inst_run(b2)
        check("installer: the main branch master — from git", bool(re.search(r"^main = master\b", cfg_of(b2), re.M)), True)
        b3 = os.path.join(home, "b-off")
        git_init(b3, "main")
        inst_run(b3, "--branches", "off")
        check("installer: --branches off → mode = off", bool(re.search(r"^mode = off\b", cfg_of(b3), re.M)), True)
        p = inst_run(os.path.join(home, "b-nogit"), "--branches", "on")
        check("installer: --branches on without git → stop", p.returncode != 0 and "is not a git repository" in p.stderr,
              True, p.stderr)
        p = inst_run(os.path.join(home, "b-nogit-ru"), "--branches", "on", "--language", "ru")
        check("installer ru: --branches on without git → stop, in Russian", p.returncode != 0
              and "не репозиторий git" in p.stderr, True, p.stderr)
        p = inst_run(os.path.join(home, "b-bad"), "--branches", "yes")
        check("installer: --branches neither on nor off → stop", p.returncode != 0, True, p.stderr)
        b4 = os.path.join(home, "b-word")
        git_init(b4, "main")
        inst_run(b4, "--word-merge", "вливай")
        check("installer: --word-merge → into [words]", bool(re.search(r"^merge = вливай", cfg_of(b4), re.M)), True)
        tz_b = os.path.join(home, "b-main-tz")
        p = subprocess.run(["bash", inst, "--role", "tz", "--window", tz_b, "--project", b1],
                           capture_output=True, text=True, env=env_for(home, tz_b), timeout=30)
        check("installer: spec window → mode = off", bool(re.search(r"^mode = off\b", cfg_of(tz_b), re.M)), True)
        check("installer: spec window → no line about the window files", "not in git yet" in p.stdout, False, p.stdout)

        p = inst_run(os.path.join(home, "uz3"), "--language", "Uzbek!")
        check("a bad language code → the installer stops", p.returncode != 0 and "a language code" in p.stderr, True, p.stderr)
        # the installer's messages are in the --language: ru — Russian, the rest (en, uz, not set) — English
        cyr = re.compile("[А-Яа-яЁё]")
        p = inst_run(os.path.join(home, "msg-ru"), "--language", "ru")
        check("installer ru: messages in Russian", p.returncode == 0 and "создан:" in p.stdout
              and "в .gitignore проекта стоит добавить" in p.stdout and "Запуск окна" in p.stdout, True, p.stdout)
        p = inst_run(os.path.join(home, "msg-ru"), "--language", "ru")
        check("installer ru again → «есть, не трогаю»", "есть, не трогаю" in p.stdout, True, p.stdout)
        p = inst_run(os.path.join(home, "msg-en"), "--language", "en")
        check("installer en: messages in English, no Cyrillic", p.returncode == 0 and "created:" in p.stdout
              and "Starting the window" in p.stdout and not cyr.search(p.stdout + p.stderr), True, p.stdout + p.stderr)
        check("installer without --language: no Cyrillic", bool(cyr.search(p_gi2.stdout + p_gi2.stderr)), False,
              p_gi2.stdout)
        check("installer from a folder → start with --plugin-dir", "--plugin-dir" in p_gi2.stdout, True, p_gi2.stdout)
        p = p_gi2

        # ---- the truth rule for the scripts' texts: no claims the script did not check (Russian window) ----
        unverified = ("НЕ установлен", "не установлен)", "установлен для всех", "на уровне пользователя ничего",
                      "→ PASS", "всё работает", "охрана работает")
        nocfg = os.path.join(home, "nocfg")
        os.makedirs(nocfg)
        texts = {"install.sh": p.stdout + p.stderr,
                 "mark.py SessionStart (set up)": run(MARK, home, proj, {"hook_event_name": "SessionStart"})[1],
                 "mark.py SessionStart (setup mode)": run(MARK, home, nocfg, {"hook_event_name": "SessionStart"})[1],
                 "guard.py (setup mode)": guard(home, nocfg, B, "ls")[1],
                 "plugin_load_info (folder)": mark_mod.plugin_load_info(os.path.dirname(HOOKS), home, proj),
                 "plugin_load_info (cache)": mark_mod.plugin_load_info(cache_plugin, home, proj)}
        for name, text in texts.items():
            bad = [u for u in unverified if u in text]
            check(f"truth in the text: {name} — no unverified claims", bad, [], text[:300])

        # ---- the sample config unedited: [guard] deny is empty (the examples are comments only) ----
        ex = os.path.join(home, "ex")
        os.makedirs(ex)
        shutil.copy(os.path.join(os.path.dirname(HOOKS), "setup", "project.config.example"),
                    os.path.join(ex, "project.config"))
        check("the unedited sample config is read", guard(home, ex, B, "ls")[0], 0)
        check("the unedited sample config: make release is not forbidden", guard(home, ex, B, "make release")[0], 0)

        # ---- the key words [words] in the human's language ----
        def words_window(name, text):
            d = os.path.join(home, name)
            os.makedirs(d)
            with open(os.path.join(d, "project.config"), "w", encoding="utf-8") as f:
                f.write("[project]\nroot = .\n" + text + "\n[window]\nrole = coder\n")
            return d, os.path.join(d, ".two-windows", "deploy.mark")

        en, en_mark = words_window("w-en", "language = en")
        for prompt, want in (("deploy", True), ("yes, deploy", True), ("деплой", False)):
            if os.path.exists(en_mark):
                os.remove(en_mark)
            mark(home, en, prompt)
            check(f"en set: «{prompt}» → the mark is {'set' if want else 'not set'}", os.path.exists(en_mark), want)
        own, own_mark = words_window("w-own", "language = ru\n[words]\ndeploy = выкатить, выкатывай")
        mark(home, own, "выкатить")
        check("own words: «выкатить» → the mark is set", os.path.exists(own_mark), True)
        os.remove(own_mark)
        mark(home, own, "деплой")
        check("own words: «деплой» (not in the list) → no mark", os.path.exists(own_mark), False)
        for name, text in (("an empty list", "language = ru\n[words]\ndeploy = ,"),
                           ("an unknown key", "language = ru\n[words]\nfoo = x"),
                           ("a language without a set and without words", "language = de")):
            d, _ = words_window(f"w-bad-{len(results)}", text)
            rc, out = guard(home, d, B, "ls")
            check(f"[words] broken ({name}) → stop", rc, 2, out)
        full = "\n".join(f"{k} = {k}-wort" for k in ("deploy", "ok", "allow", "yes", "save", "restore"))
        de, de_mark = words_window("w-de", "language = de\n[words]\n" + full)
        check("a language without a set, all words given → the config is read", guard(home, de, B, "ls")[0], 0)
        mark(home, de, "deploy-wort")
        check("a language without a set: own deploy word → the mark is set", os.path.exists(de_mark), True)

        # ---- the truth rule for the template's TEXTS: no ready-made claims about the human's system ----
        # (the phrases are Russian: they guard the Russian texts — README.ru.md, docs/ru, the ru folders)
        tpl_root = os.path.dirname(os.path.dirname(HOOKS))
        banned = [r"установлен для всех", r"НЕ установлен", r"на уровне пользователя ничего", r"всё работает",
                  r"охрана работает", r"→\s*PASS(?!.*жд)"]
        hits = []
        for dirpath, dirnames, filenames in os.walk(tpl_root):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "tests")]
            for fn in filenames:
                if not fn.endswith((".md", ".tpl", ".sh", ".py", ".example", ".json", ".yml")):
                    continue
                path = os.path.join(dirpath, fn)
                with open(path, encoding="utf-8", errors="replace") as f:
                    for n, text in enumerate(f, 1):
                        bare = re.sub(r"«[^»]*»", "", text)  # a quoted example in «…» is not a claim
                        for b in banned:
                            if re.search(b, bare):
                                hits.append(f"{os.path.relpath(path, tpl_root)}:{n}: {text.strip()[:80]}")
        check("the template's texts: no ready-made claims about the system (quotes in «…» are fine)", hits, [], "\n".join(hits))

        # ---- skills and commands are in English (Cyrillic only in quoted words, labels and hook messages) ----
        plug = os.path.dirname(HOOKS)
        model_texts = [os.path.join(plug, "commands", n) for n in sorted(os.listdir(os.path.join(plug, "commands")))]
        model_texts += [os.path.join(plug, "skills", n, "SKILL.md") for n in sorted(os.listdir(os.path.join(plug, "skills")))]
        too_ru = []
        for path in model_texts:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            letters = re.findall(r"[A-Za-zА-Яа-яЁё]", text)
            share = len(re.findall(r"[А-Яа-яЁё]", text)) / max(len(letters), 1)
            if share > 0.08:
                too_ru.append(f"{os.path.relpath(path, plug)}: {share:.0%}")
        check("skills and commands (11 files) are in English", (len(model_texts), too_ru), (11, []))

        # ---- the plugin's scripts are named by ${CLAUDE_PLUGIN_ROOT}, not by a path the window has to look for ----
        by_hand = []
        for path in model_texts:
            with open(path, encoding="utf-8") as f:
                if "[plugin]/" in f.read():
                    by_hand.append(os.path.relpath(path, plug))
        check("skills and commands: no «[plugin]/» path left", by_hand, [])
        with open(os.path.join(plug, "commands", "status.md"), encoding="utf-8") as f:
            check("status.md: the script is named by ${CLAUDE_PLUGIN_ROOT}",
                  "`bash ${CLAUDE_PLUGIN_ROOT}/setup/status.sh`" in f.read(), True)

        # ---- the plugin's README discloses what the plugin reads and writes: every state file the code names,
        #      the transcript read, no network ----
        state_files = set()
        for src in ("guard.py", "mark.py", "truth.py", "lock.py"):
            with open(os.path.join(plug, "hooks", src), encoding="utf-8") as f:
                state_files |= set(re.findall(r'"((?:deploy|merge|setup)\.mark|plugin\.path|stand\.lock|\w+\.log)"',
                                              f.read()))
        check("the hooks' state files are the seven known ones",
              sorted(state_files), ["deploy.mark", "guard.log", "merge.mark", "plugin.path", "setup.mark",
                                    "stand.lock", "truth.log"])
        for rname, must in (("README.md", ("session transcript", "No network", "no rotation")),
                            ("README.ru.md", ("журнал сессии", "Сети нет", "ротации нет"))):
            with open(os.path.join(plug, rname), encoding="utf-8") as f:
                rtext = f.read()
            check(f"plugin {rname}: names every state file, the transcript read, no network, the logs",
                  [x for x in sorted(state_files) + list(must) if x not in rtext], [])
        net = []  # the plugin's code makes no connections: no network modules in its scripts
        for src in sorted(os.listdir(os.path.join(plug, "hooks"))) + ["../setup/status.py"]:
            if src.endswith(".py"):
                with open(os.path.join(plug, "hooks", src), encoding="utf-8") as f:
                    if re.search(r"^\s*(?:import|from)\s+(?:urllib|http|socket|requests|ftplib|smtplib|ssl)\b",
                                 f.read(), re.M):
                        net.append(src)
        check("the plugin's scripts import no network modules", net, [])

        # ---- the root README (template repository only): the GitHub install is stated as done, the CI badge
        #      points at the workflow file that exists ----
        for rname, stale in (("README.md", "has not been run live yet"), ("README.ru.md", "пока не выполнялась")):
            rpath = os.path.join(os.path.dirname(plug), rname)
            if os.path.isfile(rpath) and os.path.isdir(os.path.join(os.path.dirname(plug), ".github")):
                with open(rpath, encoding="utf-8") as f:
                    rtext = f.read()
                check(f"{rname}: the GitHub install is stated by fact, the CI badge names workflows/test.yml",
                      (stale in rtext, "actions/workflows/test.yml/badge.svg" in rtext, os.path.isfile(os.path.join(
                          os.path.dirname(plug), ".github", "workflows", "test.yml"))), (False, True, True))

        # ---- the root README says plainly that nothing was checked on Windows (template repository only) ----
        no_win = []
        for rname, heading, honest in (("README.md", "## Windows — through WSL", "What is checked on Windows: nothing"),
                                       ("README.ru.md", "## Windows — через WSL", "Что проверено на Windows: ничего"),
                                       ("README.md", "## Why two windows", "What is not here:"),
                                       ("README.ru.md", "## Почему два окна", "Чего здесь нет:")):
            rpath = os.path.join(os.path.dirname(plug), rname)
            if os.path.isfile(rpath) and os.path.isdir(os.path.join(os.path.dirname(plug), ".github")):
                with open(rpath, encoding="utf-8") as f:
                    rtext = f.read()
                no_win += [f"{rname}: {x}" for x in (heading, honest) if x not in rtext]
        check("README en and ru: the sections «Windows» (checked: nothing) and «Why two windows»", no_win, [])

        # ---- files for contributors (template repository only) ----
        repo = os.path.dirname(plug)
        if os.path.isdir(os.path.join(repo, ".github")):
            contrib = ["CONTRIBUTING.md", "ROADMAP.md", os.path.join(".github", "PULL_REQUEST_TEMPLATE.md"),
                       os.path.join(".github", "ISSUE_TEMPLATE", "bug_report.md"),
                       os.path.join(".github", "ISSUE_TEMPLATE", "feature_request.md")]
            missing = [n for n in contrib if not os.path.isfile(os.path.join(repo, n))]
            how = ""
            if not missing:
                with open(os.path.join(repo, "CONTRIBUTING.md"), encoding="utf-8") as f:
                    how = f.read()
            dates = []  # the roadmap promises no dates: no year-month, no quarter, no "by <month>"
            if not missing:
                with open(os.path.join(repo, "ROADMAP.md"), encoding="utf-8") as f:
                    dates = re.findall(r"\b20\d\d\b|\bQ[1-4]\b|\bby (?:January|February|March|April|May|June|July|"
                                       r"August|September|October|November|December)\b", f.read())
            check("contributors' files exist, CONTRIBUTING names the check command, ROADMAP has no dates",
                  (missing, "bash tests/ci.sh" in how, dates), ([], True, []))
            # the first screen of the README names what this is and how to install it (local scope only)
            with open(os.path.join(repo, "README.md"), encoding="utf-8") as f:
                first = "".join(f.readlines()[:30])
            check("README: the first 30 lines say «Claude Code plugin» and give the install lines with --scope local",
                  [x for x in ("Claude Code plugin", "claude plugin marketplace add https://github.com/",
                               "claude plugin install xursa-two-windows@xursa --scope local",
                               "/xursa-two-windows:start") if x not in first], [])
            sec_path = os.path.join(repo, "SECURITY.md")
            sec = ""
            if os.path.isfile(sec_path):
                with open(sec_path, encoding="utf-8") as f:
                    sec = f.read()
            check("SECURITY.md: private vulnerability reporting, no mail address, linked from CONTRIBUTING",
                  ("private vulnerability reporting" in sec, re.findall(r"[\w.+-]+@[\w-]+\.\w+", sec),
                   "SECURITY.md" in how), (True, [], True))

        # ---- docs/demo.sh (template repository only): every hook answers as the demo says, nothing local on screen ----
        demo_sh = os.path.join(repo, "docs", "demo.sh")
        if os.path.isfile(demo_sh):
            r = subprocess.run(["bash", demo_sh], capture_output=True, text=True, timeout=120,
                               env=dict(env_for(home, None), DEMO_FAST="1", NO_COLOR="1", LANG="C.UTF-8"))
            shown = r.stdout + r.stderr
            check("demo.sh: code 0 — every hook answered as the demo expects", r.returncode, 0, shown[-1500:])
            check("demo.sh: 7 stops, 5 allowed, 1 held on the screen",
                  (shown.count("hook: STOP"), shown.count("hook: allowed"), shown.count("hook: HELD")), (7, 5, 1),
                  shown[-1500:])
            check("demo.sh: no temporary or repository paths on the screen",
                  [p for p in (repo, home, base, "/tmp/", "/root", "/home/") if p in shown], [], shown[-1500:])
            # the recording in the repository is the same demo: the same step titles, nothing local in it
            cast = os.path.join(repo, "docs", "demo.cast")
            if os.path.isfile(cast):
                with open(cast, encoding="utf-8") as f:
                    cast_lines = f.read().splitlines()
                played = re.sub(r"\x1b\[[0-9;]*m", "", "".join(json.loads(x)[2] for x in cast_lines[1:]))
                titles = re.findall(r"^\d\. .+$", shown, re.M)
                check("demo.cast: asciicast v2 with the same 6 step titles as demo.sh prints now",
                      (json.loads(cast_lines[0]).get("version"), len(titles), [t for t in titles if t not in played]),
                      (2, 6, []))
                check("demo.cast: no local paths in the recording",
                      [p for p in (repo, "/tmp/", "/root", "/home/") if p in played], [])

        # ---- status.py: a project repository without a first commit is a state, not "don't know" ----
        status_py = os.path.join(plug, "setup", "status.py")
        for lang, want in (("en", "main, no commits yet"), ("ru", "main, коммитов ещё нет")):
            nc = os.path.join(home, f"nocommit-{lang}")
            os.makedirs(nc)
            with open(os.path.join(nc, "project.config"), "w", encoding="utf-8") as f:
                f.write(f"[project]\nroot = .\nlanguage = {lang}\n[window]\nrole = coder\n")
            subprocess.run(["git", "-C", nc, "init", "-q", "-b", "main"], check=True, capture_output=True)
            rc, out = run(status_py, home, nc, {})
            check(f"status ({lang}): git without commits → «{want}»", rc == 0 and want in out
                  and "Needed a single revision" not in out, True, out)
        subprocess.run(["git", "-C", nc, "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q",
                        "--allow-empty", "-m", "first"], check=True, capture_output=True)
        rc, out = run(status_py, home, nc, {})
        check("status: after the first commit → «main @ hash»", bool(re.search(r"main @ [0-9a-f]{7}", out))
              and "коммитов ещё нет" not in out, True, out)

        # ---- manifests: no placeholders left, one version everywhere ----
        manifests = {"plugin.json": os.path.join(plug, ".claude-plugin", "plugin.json"),
                     "marketplace.json": os.path.join(tpl_root, ".claude-plugin", "marketplace.json"),
                     "plugin/README.md": os.path.join(plug, "README.md"),
                     "plugin/README.ru.md": os.path.join(plug, "README.ru.md")}
        placeholder = re.compile(r"ЧЕРНОВИК|DRAFT|\[ВЛАДЕЛЕЦ\]|\[OWNER\]|\[ДАТА|\[DATE|TODO:|example\.com", re.I)
        left = []
        for mname, mpath in manifests.items():
            if os.path.isfile(mpath):  # marketplace.json exists only in the template repository
                with open(mpath, encoding="utf-8") as f:
                    left += [f"{mname}: {x}" for x in placeholder.findall(f.read())]
        check("manifests and the plugin's README: no placeholders left", left, [])
        with open(manifests["plugin.json"], encoding="utf-8") as f:
            pj = json.load(f)
        check("plugin.json: version is MAJOR.MINOR.PATCH", bool(re.fullmatch(r"\d+\.\d+\.\d+", pj.get("version", ""))),
              True, pj.get("version", ""))
        check("plugin.json: network.hosts is declared (the plugin reaches no host)", pj.get("network"), {"hosts": []})
        if os.path.isfile(manifests["marketplace.json"]):
            with open(manifests["marketplace.json"], encoding="utf-8") as f:
                mj = json.load(f)
            entry = [p_ for p_ in mj.get("plugins", []) if p_.get("name") == pj["name"]]
            check("marketplace.json: lists the plugin by the name from plugin.json", len(entry), 1)
            check("marketplace.json: the plugin's version, if given, equals plugin.json",
                  [e.get("version", pj["version"]) for e in entry], [pj["version"]] * len(entry))
        changelog = os.path.join(tpl_root, "CHANGELOG.md")
        if os.path.isfile(changelog):
            with open(changelog, encoding="utf-8") as f:
                top = re.search(r"^## \[(\d+\.\d+\.\d+)\]", f.read(), re.M)
            check("CHANGELOG.md: the top entry is the version from plugin.json", top.group(1) if top else None,
                  pj["version"])

        # ---- message labels: the rules of both roles name all eight ----
        # a window's rules exist in two languages: English in windows/[role], Russian in windows/ru/[role]
        setup_dir = os.path.join(os.path.dirname(HOOKS), "setup")
        tpl_words = {
            "ru": {"dir": ("windows", "ru"),
                   "labels": ["[ТЗ]", "[ОК]", "[ПЛАН]", "[ВОПРОС]", "[СТЕНД]", "[ДИФФ]", "[ГОТОВО]", "[БЛОКЕР]"],
                   "hash": ["git show --numstat", "[хеш] сверен", "merge --ff-only", "[branches] mode = on"],
                   "lock": ("Замок стенда", "/unlock"),
                   "waiting": ["notify_when_idle", "ИТОГ", "[stand] timeout_min", "не опрашиваю"],
                   "sverka": ["Сверка входящего", "сверено мной", "со слов", "Не соглашаться без оснований"]},
            "en": {"dir": ("windows",),
                   "labels": ["[SPEC]", "[OK]", "[PLAN]", "[QUESTION]", "[RUN]", "[DIFF]", "[DONE]", "[BLOCKER]"],
                   "hash": ["git show --numstat", "[hash] verified", "merge --ff-only", "[branches] mode = on"],
                   "lock": ("Stand lock", "/unlock"),
                   "waiting": ["notify_when_idle", "RESULT", "[stand] timeout_min", "do not poll"],
                   "sverka": ["Checking what comes in", "verified by me", "according to",
                              "Do not agree without grounds"]},
        }
        for tl, tw in tpl_words.items():
            for role in ("spec", "coder"):
                with open(os.path.join(setup_dir, *tw["dir"], role, "CLAUDE.md.tpl"), encoding="utf-8") as f:
                    rules = f.read()
                who = f"CLAUDE.md.tpl ({tl}, {role})"
                check(f"{who}: all 8 message labels", [x for x in tw["labels"] if x not in rules], [])
                check(f"{who}: \"ok\" with the hash and branch mode", [x for x in tw["hash"] if x not in rules], [])
                check(f"{who}: the stand lock", [x for x in tw["lock"] if x.lower() not in rules.lower()], [])
                check(f"{who}: idle and the run limit", [x for x in tw["waiting"] if x not in rules], [])
                check(f"{who}: checking what comes in and \"do not agree\"", [x for x in tw["sverka"] if x not in rules], [])
        # the same placeholders {{…}} and the same sections "## N." in the rules of both languages
        for role in ("spec", "coder"):
            both = [open(os.path.join(setup_dir, *tpl_words[tl]["dir"], role, "CLAUDE.md.tpl"), encoding="utf-8").read()
                    for tl in ("ru", "en")]
            check(f"CLAUDE.md.tpl ({role}): placeholders ru = en",
                  sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", both[0]))), sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", both[1]))))
            check(f"CLAUDE.md.tpl ({role}): section numbers ru = en",
                  re.findall(r"^## (\d+)\.", both[0], re.M), re.findall(r"^## (\d+)\.", both[1], re.M))
        # the sample config: the keys of the Russian and English samples match
        def cfg_keys(name):
            cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#",))
            cp.read(os.path.join(setup_dir, name), encoding="utf-8")
            return {s: sorted(cp[s]) for s in cp.sections()}
        check("project.config: keys of the samples ru = en", cfg_keys("project.config.ru.example"),
              cfg_keys("project.config.example"))
        # the installer: language → the window's files (ru — Russian and NAHODKI.md; en, no language, no translation —
        # English and FINDINGS.md)
        inst_lang = os.path.join(setup_dir, "install.sh")
        for tl, args, head, fname in (("ru", ["--language", "ru"], "Окно ТЗ", "NAHODKI.md"),
                                      ("en", ["--language", "en"], "Spec window", "FINDINGS.md"),
                                      ("no language", [], "Spec window", "FINDINGS.md"),
                                      ("uz", ["--language", "uz", "--word-deploy", "a", "--word-ok", "b", "--word-allow",
                                              "c", "--word-yes", "d", "--word-save", "e", "--word-restore", "f"],
                                       "Spec window", "FINDINGS.md")):
            wl = os.path.join(home, "w-lang-" + tl.replace(" ", "-"))
            pl = os.path.join(home, "p-lang-" + tl.replace(" ", "-"))
            os.makedirs(pl)
            p = subprocess.run(["bash", inst_lang, "--role", "spec", "--window", wl, "--project", pl] + args,
                               capture_output=True, text=True, env=env_for(home, pl))
            try:
                made = open(os.path.join(wl, "CLAUDE.md"), encoding="utf-8").read()
                lang_line = re.search(r"^language = (\S+)", open(os.path.join(wl, "project.config"),
                                                               encoding="utf-8").read(), re.M).group(1)
            except (OSError, AttributeError):
                made, lang_line = "", "?"
            others = [n for n in ("NAHODKI.md", "FINDINGS.md") if n != fname and os.path.exists(os.path.join(wl, n))]
            check(f"installer, language {tl}: rules «{head}», findings file {fname}, language in the config",
                  (p.returncode, head in made, "{{" in made, os.path.isfile(os.path.join(wl, fname)), others, lang_line),
                  (0, True, False, True, [], args[1] if args else "en"), p.stderr[-300:])
            check(f"installer, language {tl}: guard reads the created config", guard(home, wl, B, "ls")[0], 0)

        # ---- branch mode: a task branch, merge on the human's word, deploy from the main branch ----
        br = os.path.join(home, "w-br")
        os.makedirs(os.path.join(br, "docs"))
        br_cfg = ("[project]\nroot = .\nlanguage = ru\n[window]\nrole = coder\n[commands]\ndeploy = ./deploy.sh\n"
                  "[coder]\nalways = HANDOFF.md, docs/\n")
        with open(os.path.join(br, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg + "[branches]\nmode = on\nprefix = tz/\n")
        git_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "GIT_CONFIG_NOSYSTEM": "1"}

        def g(*args):
            subprocess.run(["git", "-C", br, "-c", "user.name=t", "-c", "user.email=t@example.com",
                            "-c", "advice.detachedHead=false"] + list(args),
                           check=True, capture_output=True, env=git_env)

        def put(name, text):
            with open(os.path.join(br, name), "w", encoding="utf-8") as f:
                f.write(text)

        def bg(cmd, session="S1"):
            return guard(home, br, B, cmd, session)[0]

        merge_mark = os.path.join(br, ".two-windows", "merge.mark")
        br_deploy_mark = os.path.join(br, ".two-windows", "deploy.mark")

        def drop(path):
            if os.path.exists(path):
                os.remove(path)

        g("init", "-q")
        g("symbolic-ref", "HEAD", "refs/heads/main")
        put("src.py", "print(1)\n")
        put("HANDOFF.md", "# HANDOFF\n")
        put("docs/plan.md", "# plan\n")
        put(".gitignore", ".two-windows/\nproject.config\n")
        g("add", "-A")
        g("commit", "-qm", "start")

        # a commit on the main branch: only files from always
        put("src.py", "print(2)\n")
        g("add", "src.py")
        check("branches: a code commit on main → stop", bg("git commit -m x"), 2)
        put("HANDOFF.md", "# HANDOFF\n- step\n")
        g("add", "HANDOFF.md")
        check("branches: a mixed index (always + code) on main → stop", bg("git commit -m x"), 2)
        g("reset", "-q", "src.py")
        check("branches: only always files in the index on main → allowed", bg("git commit -m x"), 0)
        check("branches: commit -am on main → stop", bg("git commit -am x"), 2)
        check("branches: commit --amend on main → stop", bg("git commit --amend -m x"), 2)
        g("commit", "-qm", "log")
        g("checkout", "-q", "--", "src.py")
        check("branches: an empty index on main → stop (add and commit separately)", bg("git commit -m x"), 2)
        check("branches: git add and git commit in one command on main → stop", bg("git add src.py && git commit -m x"), 2)

        # a new branch: its name and "one topic at a time"
        for cmd in ("git checkout -b feature", "git checkout -b tz/a..b", 'git checkout -b "tz/a b"',
                    "git checkout -b tz/x/y", "git switch -c export", "git branch feature", "git checkout -b tz/"):
            check(f"branches: «{cmd}» (a name against the rule) → stop", bg(cmd), 2)
        for cmd in ("git checkout -b tz/export", "git switch -c tz/export", "git branch tz/export",
                    "git switch --create=tz/export"):
            check(f"branches: «{cmd}» → allowed", bg(cmd), 0)
        for cmd in ("git checkout -B tz/export", "git switch -C tz/export", "git checkout -B main",
                    "git switch -C main", "git checkout --orphan tz/new", "git checkout --detach"):
            check(f"branches: «{cmd}» (forced) → stop", bg(cmd), 2)
        g("branch", "tz/export")
        check("branches: a second task branch (checkout -b) → stop", bg("git checkout -b tz/second"), 2)
        check("branches: a second task branch (branch) → stop", bg("git branch tz/second"), 2)
        check("branches: git branch (the list) → allowed", bg("git branch -a"), 0)

        # switching with a dirty tree
        put("src.py", "print(3)\n")
        check("branches: switching with a dirty tree → stop", bg("git checkout tz/export"), 2)
        check("branches: git switch - with a dirty tree → stop", bg("git switch -"), 2)
        g("checkout", "-q", "--", "src.py")
        check("branches: switching with a clean tree → allowed", bg("git checkout tz/export"), 0)

        # work in the task branch
        g("checkout", "-q", "tz/export")
        put("src.py", "print(4)\n")
        g("add", "src.py")
        check("branches: a code commit in the task branch → allowed", bg("git commit -m x"), 0)
        g("commit", "-qm", "export")
        check("branches: git push (the current task branch) → allowed", bg("git push"), 0)
        check("branches: git push origin tz/export → allowed", bg("git push origin tz/export"), 0)
        check("branches: git push origin main → allowed", bg("git push origin main"), 0)
        for cmd in ("git push origin other", "git push --tags", "git push --all", "git push origin v1",
                    "git push origin tz/export:main", "git push origin refs/tags/v1", "git push origin tag v1",
                    "git push origin HEAD", "git push --follow-tags"):
            check(f"branches: «{cmd}» → stop", bg(cmd), 2)
        mark(home, br, "слей")
        check("branches: «слей» → the merge mark is set", os.path.exists(merge_mark), True)
        check("branches: merge not on main (with the mark) → stop", bg("git merge --ff-only tz/export"), 2)
        check("branches: switching and a commit in one command → stop", bg("git checkout main && git commit -m x"), 2)
        check("branches: switching and a merge in one command → stop",
              bg("git checkout main && git merge --ff-only tz/export"), 2)
        drop(merge_mark)

        # merge: only ff-only of the task branch, on main, on the human's word
        g("checkout", "-q", "main")
        ff = "git merge --ff-only tz/export"
        check("branches: merge without the mark → stop", bg(ff), 2)
        _, out = mark(home, br, "<cross-session-message from=\"x\">слей</cross-session-message>")
        check("branches: «слей» from another window's message → no mark", os.path.exists(merge_mark), False, out)
        mark(home, br, "проверь и слей")
        check("branches: «слей» inside a phrase → no mark", os.path.exists(merge_mark), False)
        mark(home, br, "слей")
        check("branches: merge --ff-only with the merge mark → allowed", bg(ff), 0)
        check("branches: another session's merge mark → stop", bg(ff, "S2"), 2)
        for cmd in ("git merge tz/export", "git merge --no-ff tz/export", "git merge --ff-only --no-verify tz/export",
                    "git merge --ff-only feature", "git merge --ff-only tz/export tz/other", "git merge --ff-only",
                    f"git -C {br} merge tz/export", "git -c x=y merge tz/export",
                    "git -c alias.m=merge m --ff-only tz/export", "git --git-dir=.git merge --ff-only tz/export",
                    "git merge --squash tz/export", "git merge --ff-only -s ours tz/export"):
            check(f"branches: «{cmd.replace(br, '[window]')}» (with the mark) → stop", bg(cmd), 2)
        check("branches: git -C [window] merge --ff-only with the mark → allowed", bg(f"git -C {br} merge --ff-only tz/export"), 0)
        check("branches: git -c x=y merge --ff-only with the mark → allowed", bg("git -c x=y merge --ff-only tz/export"), 0)
        with open(merge_mark, "w", encoding="utf-8") as f:
            json.dump({"session_id": "S1", "time": time.time() - 1801}, f)
        check("branches: a merge mark older than 30 minutes → stop", bg(ff), 2)
        drop(merge_mark)
        mark(home, br, "деплой")
        check("branches: merge --ff-only on the deploy word → allowed", bg(ff), 0)

        # moving the main branch, and history
        for cmd in ("git rebase tz/export", "git pull", "git pull --ff-only", "git branch -f main HEAD~1",
                    "git branch -D main", "git branch -d main", "git branch -m main old", "git branch -M tz/export main",
                    "git update-ref refs/heads/main HEAD~1", "git symbolic-ref HEAD refs/heads/tz/export",
                    "git reset HEAD~1", "git reset --soft HEAD~1", "git cherry-pick tz/export",
                    "git worktree add wt2 tz/export", "git branch -D tz/export"):
            check(f"branches: «{cmd}» → stop", bg(cmd), 2)
        check("branches: git reset (unstage) → allowed", bg("git reset"), 0)
        check("branches: git branch -d of the task branch → allowed", bg("git branch -d tz/export"), 0)

        # deploy: only from the main branch and with a clean tree (the deploy mark is alive)
        check("branches: deploy from main, a clean tree → allowed", bg("./deploy.sh"), 0)
        put("src.py", "print(5)\n")
        check("branches: deploy from main, a dirty tree → stop", bg("./deploy.sh"), 2)
        g("checkout", "-q", "--", "src.py")
        g("checkout", "-q", "tz/export")
        rc, out = guard(home, br, B, "./deploy.sh")
        check("branches: deploy from the task branch → stop", rc, 2, out)
        check("branches: the deploy stop names the main branch", "«main»" in out, True, out)
        check("branches: switching and a deploy in one command → stop", bg("git checkout main && ./deploy.sh"), 2)
        g("checkout", "-q", "main")
        drop(br_deploy_mark)
        check("branches: deploy without the mark → stop", bg("./deploy.sh"), 2)

        # a foreign branch: a commit goes only into the task branch
        g("checkout", "-q", "-b", "feature")
        put("src.py", "print(6)\n")
        g("add", "src.py")
        check("branches: a commit in a branch against the rule → stop", bg("git commit -m x"), 2)

        # the mode is off (no [branches] section) — as before
        with open(os.path.join(br, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg)
        check("branches off: a commit in any branch → allowed", bg("git commit -m x"), 0)
        check("branches off: git merge without options → allowed", bg("git merge tz/export"), 0)
        check("branches off: git checkout -b any name → allowed", bg("git checkout -b anything"), 0)
        mark(home, br, "слей")
        check("branches off: «слей» → no merge mark", os.path.exists(merge_mark), False)
        mark(home, br, "деплой")
        check("branches off: deploy from any branch by the mark → allowed", bg("./deploy.sh"), 0)
        with open(os.path.join(br, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg + "[branches]\nmode = maybe\n")
        check("branches: mode neither on nor off → everything stops", bg("ls"), 2)
        with open(os.path.join(br, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg + "[branches]\nmode = on\nmain = task/main\n")
        check("branches: main starts with prefix → everything stops", bg("ls"), 2)
        # prefix not set → task/
        with open(os.path.join(br, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg + "[branches]\nmode = on\n")
        rc_def, out_def = guard(home, br, B, "git branch tz/zzz")
        check("branches: the default prefix task/ — the name tz/zzz → stop with «task/»", rc_def == 2 and "task/[тема]" in out_def,
              True, out_def)
        # the spec window's role: spec; the old tz is a synonym
        for rname in ("spec", "tz"):
            wspec = os.path.join(home, "w-role-" + rname)
            os.makedirs(wspec)
            with open(os.path.join(wspec, "project.config"), "w", encoding="utf-8") as f:
                f.write(f"[project]\nroot = {br}\n[window]\nrole = {rname}\n")
            check(f"role = {rname}: a write to the project → stop, a read → allowed, a write at home → allowed",
                  (guard(home, wspec, W, os.path.join(br, "x.py"))[0], guard(home, wspec, R, os.path.join(br, "x.py"))[0],
                   guard(home, wspec, W, os.path.join(wspec, "HANDOFF.md"))[0]), (2, 0, 0))
        inst_role = os.path.join(os.path.dirname(HOOKS), "setup", "install.sh")
        for rname in ("spec", "tz"):
            wi = os.path.join(home, "w-inst-" + rname)
            p = subprocess.run(["bash", inst_role, "--role", rname, "--window", wi, "--project", br],
                               capture_output=True, text=True, env=env_for(home, br))
            try:
                made = open(os.path.join(wi, "project.config"), encoding="utf-8").read()
            except OSError:
                made = ""
            check(f"installer --role {rname}: role = spec in the config, the spec window's files are created",
                  p.returncode == 0 and re.search(r"^role = spec\b", made, re.M) is not None
                  and os.path.isfile(os.path.join(wi, "HANDOFF.md")), True, p.stderr[-300:])
        # not a git repository with mode = on — deploy and commit stop (no fact about the branch can be had)
        nogit = os.path.join(home, "w-nogit")
        os.makedirs(nogit)
        with open(os.path.join(nogit, "project.config"), "w", encoding="utf-8") as f:
            f.write(br_cfg + "[branches]\nmode = on\nprefix = tz/\n")
        mark(home, nogit, "деплой")
        check("branches: the folder is not git, deploy → stop", guard(home, nogit, B, "./deploy.sh")[0], 2)
        check("branches: the folder is not git, an ordinary command → allowed", guard(home, nogit, B, "ls")[0], 0)

        # ---- the stand lock: while a run is going, the Coder window does not change the project ----
        LOCKPY = os.path.join(HOOKS, "lock.py")
        st = os.path.join(home, "w-st")
        os.makedirs(os.path.join(st, "scripts"))
        os.makedirs(os.path.join(st, "docs"))
        os.makedirs(os.path.join(st, ".two-windows"))
        st_cfg = ("[project]\nroot = .\nlanguage = ru\n[window]\nrole = coder\n"
                  "[commands]\nstand = scripts/check.sh --full\ndeploy = ./deploy.sh\n[coder]\nalways = docs/\n")
        with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
            f.write(st_cfg)
        with open(os.path.join(st, ".two-windows", "allowed-files.txt"), "w", encoding="utf-8") as f:
            f.write("src.py\n")
        with open(os.path.join(st, "src.py"), "w", encoding="utf-8") as f:
            f.write("print(1)\n")
        stopf, ready = os.path.join(base, "st-stop"), os.path.join(base, "st-ready")
        run_script = (f'#!/usr/bin/env bash\n# a sample run: the lock at the start, the release on exit\n'
                      f'"{sys.executable}" -B "{LOCKPY}" lock "$1" $$ || exit 3\n'
                      f'trap \'"{sys.executable}" -B "{LOCKPY}" release $$\' EXIT\n'
                      f'touch "{ready}"\nwhile [ ! -e "{stopf}" ]; do sleep 0.1; done\n')
        for name in ("check.sh", "other.sh"):
            with open(os.path.join(st, "scripts", name), "w", encoding="utf-8") as f:
                f.write(run_script)
        st_lock = os.path.join(st, ".two-windows", "stand.lock")
        st_log = os.path.join(st, ".two-windows", "guard.log")
        fakebin, docker_out = os.path.join(base, "fakebin"), os.path.join(base, "docker-out")
        os.makedirs(fakebin)
        with open(os.path.join(fakebin, "docker"), "w", encoding="utf-8") as f:
            f.write(f'#!/bin/sh\n[ -e "{docker_out}.fail" ] && exit 1\ncat "{docker_out}" 2>/dev/null\nexit 0\n')
        os.chmod(os.path.join(fakebin, "docker"), 0o755)
        old_path = os.environ.get("PATH", "/usr/bin:/bin")
        os.environ["PATH"] = fakebin + os.pathsep + old_path

        def sg(tool, inp):
            return guard(home, st, tool, inp)

        def lockpy(*args, cwd=None):
            return subprocess.run([sys.executable, "-B", LOCKPY] + list(args), capture_output=True, text=True,
                                  env=env_for(home, st), cwd=cwd or st, timeout=20)

        def start_run(script="check.sh", name="run-a"):
            for p_ in (stopf, ready):
                drop(p_)
            pr = subprocess.Popen(["bash", os.path.join(st, "scripts", script), name], env=env_for(home, st), cwd=st,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            for _ in range(100):
                if os.path.exists(ready) or pr.poll() is not None:
                    break
                time.sleep(0.05)
            return pr

        def end_run(pr):
            with open(stopf, "w"):
                pass
            pr.wait(timeout=10)

        src = os.path.join(st, "src.py")
        try:
            check("lock: no lock file → a write to a plan file is allowed", sg("Write", src)[0], 0)
            check("lock: lock.py state from the window → allowed", sg(B, f"python3 {LOCKPY} state")[0], 0)
            for cmd in (f"python3 {LOCKPY} lock run-a 1", f"python3 {LOCKPY} release 1", f"python3 {LOCKPY} unlock",
                        f"bash -c 'python3 {LOCKPY} unlock'", f"python3 -B '{LOCKPY}' unlock",
                        "bash scripts/other.sh run-a"):
                check(f"lock: «{cmd.replace(LOCKPY, 'lock.py')[:50]}» from the window → stop", sg(B, cmd)[0], 2)
            check("lock: a run script from [stand] scripts (bash scripts/check.sh) → allowed",
                  sg(B, "bash scripts/check.sh run-a")[0], 0)

            pr = start_run()
            check("lock: the run script set the lock file", os.path.exists(st_lock), True, pr.stderr.read() if pr.poll() else "")
            check("lock: the lock file's mode is 600", oct(os.stat(st_lock).st_mode & 0o777) if os.path.exists(st_lock) else "", "0o600")
            rc, out = sg("Write", src)
            check("lock alive: Write to the project → stop", rc, 2, out)
            check("lock alive: the stop names the run and the PID", "run-a" in out and str(pr.pid) in out, True, out)
            check("lock alive: Edit in the project → stop", sg("Edit", src)[0], 2)
            for cmd in ("echo x > src.py", "sed -i s/1/2/ src.py", "cp docs/a.md src.py", "rm src.py",
                        "git checkout tz/export", "git stash", "git merge --ff-only tz/export", "git reset --hard",
                        "git checkout -- src.py"):
                check(f"lock alive: «{cmd}» → stop", sg(B, cmd)[0], 2)
            check("lock alive: a write to [coder] always (docs/) → allowed", sg("Write", os.path.join(st, "docs", "plan.md"))[0], 0)
            check("lock alive: a write outside the project (a temporary folder) → allowed",
                  sg(B, f"echo x > {os.path.join(base, 'report.txt')}")[0], 0)
            check("lock alive: reading and git status → allowed", sg(B, "git status && cat src.py")[0], 0)
            check("lock alive: git add, git commit → allowed", sg(B, "git commit -m x")[0], 0)
            mark(home, st, "деплой")
            rc, out = sg(B, "./deploy.sh")
            check("lock alive: deploy by the mark → stop", rc, 2, out)
            check("lock alive: the lock does not concern the spec window", guard(home, tzw, B, "ls")[0], 0)
            p2 = start_run(name="run-b")
            p2.wait(timeout=10)
            check("lock alive: a second run does not start (lock refused)", p2.returncode, 3, p2.stderr.read())
            with open(ready, "w"):
                pass
            check("lock alive: the lock file is still the first run's", f"pid={pr.pid}\n" in open(st_lock).read(), True)
            check("lock alive: unlock → refused, the lock file stays", lockpy("unlock").returncode == 1 and os.path.exists(st_lock), True)
            check("lock alive: lock.py state → alive", "alive" in lockpy("state").stdout, True)
            r = lockpy("release", str(os.getpid()))
            check("lock: release by another process (not a run script) → refused", r.returncode == 1 and os.path.exists(st_lock),
                  True, r.stderr)
            end_run(pr)
            check("lock: the run script ended → the lock file is removed", os.path.exists(st_lock), False)
            check("lock: after the run a write is allowed", sg("Write", src)[0], 0)
            check("lock: after the run a deploy by the mark is allowed", sg(B, "./deploy.sh")[0], 0)

            # lock not from a run script
            r = lockpy("lock", "run-x", str(os.getpid()))
            check("lock: lock from a process not in [stand] scripts → refused", r.returncode == 1 and not os.path.exists(st_lock),
                  True, r.stderr)
            sl = subprocess.Popen(["sleep", "30"])
            r = lockpy("lock", "run-x", str(sl.pid))
            check("lock: lock with the PID of a non-ancestor → refused", r.returncode == 1 and not os.path.exists(st_lock), True, r.stderr)
            sl.kill()
            sl.wait()
            check("lock: lock with a bad name → refused", lockpy("lock", "a/b", "1").returncode != 0, True)
            po = start_run(script="other.sh")
            po.wait(timeout=10)
            check("lock: a script not in [stand] scripts cannot set the lock file", po.returncode == 3
                  and not os.path.exists(st_lock), True, po.stderr.read())

            # 2. the process died (no PID), no containers → the lock file is removed by the hook, a write is allowed
            pr = start_run()
            pr.kill()
            pr.wait()
            check("lock: the run was killed → the lock file is left", os.path.exists(st_lock), True)
            check("lock dead: lock.py state → dead", "dead" in lockpy("state").stdout, True)
            check("lock dead: a write → allowed", sg("Write", src)[0], 0)
            check("lock dead: the hook removed the lock file", os.path.exists(st_lock), False)
            check("lock dead: a line in guard.log", os.path.exists(st_log) and "замок стенда снят" in open(st_log).read(), True)

            # 3. the process died, a stand container remains → doubt, the lock holds
            with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
                f.write(st_cfg + "[stand]\ncontainers = verify-{name}-*\n")
            pr = start_run()
            pr.kill()
            pr.wait()
            with open(docker_out, "w") as f:
                f.write("other-app\nverify-run-a-1\n")
            rc, out = sg("Write", src)
            check("lock doubt: the process died, a container remains → stop", rc, 2, out)
            check("lock doubt: the stop has [БЛОКЕР] and a line for the human", "[БЛОКЕР]" in out and "lock.py unlock" in out, True, out)
            check("lock doubt: the lock file stays", os.path.exists(st_lock), True)
            check("lock doubt (containers): unlock → refused", lockpy("unlock").returncode == 1 and os.path.exists(st_lock), True)
            with open(docker_out, "w") as f:
                f.write("other-app\nverify-run-b-1\n")
            check("lock: another run's container does not count → a write is allowed", sg("Write", src)[0], 0)
            pr = start_run()
            pr.kill()
            pr.wait()
            with open(docker_out + ".fail", "w"):
                pass
            check("lock doubt: docker did not answer → stop", sg("Write", src)[0], 2)
            os.remove(docker_out + ".fail")
            os.remove(docker_out)
            check("lock: docker answered, no containers → a write is allowed", sg("Write", src)[0], 0)
            with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
                f.write(st_cfg)

            # 1. the PID is reused by another process (a different start time) → not alive
            with open(st_lock, "w", encoding="utf-8") as f:
                f.write(f"pid={os.getpid()}\nstart=1\nname=run-a\ndate=2000-01-01 00:00:00\ncmd=x\n")
            check("lock: the PID is alive but the start time differs → not alive, a write is allowed", sg("Write", src)[0], 0)
            check("lock: a lock file with a foreign PID is removed", os.path.exists(st_lock), False)

            # 5. a broken lock file → doubt; only the human can remove it (unlock)
            for label, text in (("pid is not a number", "pid=abc\nstart=1\nname=run-a\n"),
                                ("name with a slash", "pid=1\nstart=1\nname=a/b\n"),
                                ("an empty file", ""), ("no start", "pid=1\nname=run-a\n")):
                with open(st_lock, "w", encoding="utf-8") as f:
                    f.write(text)
                check(f"lock doubt: a broken lock file ({label}) → stop", sg("Write", src)[0], 2)
                check(f"lock doubt: a broken lock file ({label}) → a new run does not start",
                      lockpy("lock", "run-a", "1").returncode != 0 and os.path.exists(st_lock), True)
            check("lock doubt (a broken lock file): unlock by the human → removed", lockpy("unlock").returncode == 0
                  and not os.path.exists(st_lock), True)
            check("lock: after unlock a write is allowed", sg("Write", src)[0], 0)
            check("lock: unlock without a lock file → code 0", lockpy("unlock").returncode, 0)

            # the window does not write the hook's own files; swapping git through environment variables
            for f_ in ("stand.lock", "plugin.path", "guard.log"):
                check(f"lock: the window's write to .two-windows/{f_} → stop", sg("Write", os.path.join(st, ".two-windows", f_))[0], 2)
            for cmd in ("GIT_DIR=/tmp/x git status", "GIT_WORK_TREE=. git status", "env GIT_DIR=.git git log"):
                check(f"«{cmd}» → stop", sg(B, cmd)[0], 2)
            check("an ordinary variable before git → allowed", sg(B, "LANG=C git status")[0], 0)
            run(MARK, home, st, {"hook_event_name": "SessionStart"})
            check("mark.py: the plugin path is written to .two-windows/plugin.path",
                  open(os.path.join(st, ".two-windows", "plugin.path")).read().strip(), os.path.dirname(HOOKS))
            # status.py: the lines about the lock and the branches (read-only)
            r = subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(HOOKS), "setup", "status.py")],
                               capture_output=True, text=True, env=env_for(home, st), cwd=st, timeout=120)
            check("status: the line «замок стенда: none»", r.returncode == 0 and "замок стенда" in r.stdout
                  and "none" in r.stdout, True, r.stdout + r.stderr)
            check("status: the run scripts and branch mode are named", "scripts/check.sh" in r.stdout
                  and "режим веток" in r.stdout, True, r.stdout)

            # the sample run script examples/todo/scripts/check.sh (exists only in the template repository)
            ex_todo = os.path.join(os.path.dirname(os.path.dirname(HOOKS)), "examples", "todo")
            if os.path.isfile(os.path.join(ex_todo, "scripts", "check.sh")):
                exw = os.path.join(home, "w-ex")
                shutil.copytree(ex_todo, exw, ignore=shutil.ignore_patterns("__pycache__"))
                os.makedirs(os.path.join(exw, ".two-windows"))
                with open(os.path.join(exw, "project.config"), "w", encoding="utf-8") as f:
                    f.write("[project]\nroot = .\n[window]\nrole = coder\n[commands]\nstand = scripts/check.sh\n")
                with open(os.path.join(exw, ".two-windows", "plugin.path"), "w", encoding="utf-8") as f:
                    f.write(os.path.dirname(HOOKS) + "\n")
                checks = os.path.join(base, "checks")
                r = subprocess.run(["bash", "scripts/check.sh", "demo"], capture_output=True, text=True, cwd=exw,
                                   env=dict(env_for(home, exw), TODO_CHECKS=checks), timeout=60)
                raw = os.path.join(checks, "demo", "run.txt")
                check("sample check.sh: code 0, the raw output is outside the project", r.returncode == 0 and os.path.isfile(raw), True,
                      r.stdout + r.stderr)
                check("sample check.sh: the lock is released after the run",
                      os.path.exists(os.path.join(exw, ".two-windows", "stand.lock")), False)
                check("sample check.sh: no complaints about the lock", "lock" in r.stderr or "замок" in r.stderr, False, r.stderr)
                check("sample check.sh: the hook lets ./scripts/check.sh through", guard(home, exw, B, "./scripts/check.sh demo")[0], 0)
                raw_lines = open(raw, encoding="utf-8").read().splitlines() if os.path.isfile(raw) else [""]
                check("sample check.sh: the first line of the raw file is «start:»", raw_lines[0].startswith("start:"), True,
                      raw_lines[0])
                check("sample check.sh: the last line is «RESULT: PASS»", raw_lines[-1].startswith("RESULT: PASS"),
                      True, raw_lines[-1])
                check("sample check.sh (en): no Cyrillic in the raw file and the output",
                      bool(re.search("[А-Яа-яЁё]", "\n".join(raw_lines[:2] + raw_lines[-1:]) + r.stdout)), False,
                      "\n".join(raw_lines[:2]))
                ex_env = dict(env_for(home, exw), TODO_CHECKS=checks)
                r = subprocess.run(["bash", "scripts/check.sh", "fail"], capture_output=True, text=True, cwd=exw,
                                   env=dict(ex_env, TODO_CHECK_CMD="false"), timeout=60)
                last = open(os.path.join(checks, "fail", "run.txt"), encoding="utf-8").read().splitlines()[-1]
                check("sample check.sh: the check failed → «RESULT: FAIL», a non-zero code", r.returncode != 0
                      and last.startswith("RESULT: FAIL"), True, last)
                t0 = time.time()
                r = subprocess.run(["bash", "scripts/check.sh", "hang"], capture_output=True, text=True, cwd=exw,
                                   env=dict(ex_env, TODO_CHECK_CMD="sleep 60", TODO_LIMIT_SEC="1"), timeout=60)
                last = open(os.path.join(checks, "hang", "run.txt"), encoding="utf-8").read().splitlines()[-1]
                check("sample check.sh: the run hung → «RESULT: TIME LIMIT», code 124", r.returncode == 124
                      and last.startswith("RESULT: TIME LIMIT"), True, last + r.stderr)
                check("sample check.sh: hung → stopped within seconds, the lock is released", time.time() - t0 < 20
                      and not os.path.exists(os.path.join(exw, ".two-windows", "stand.lock")), True)
                # a refused second run with the same name does not wipe the raw file of the live run
                live = subprocess.Popen(["bash", "scripts/check.sh", "same"], cwd=exw, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, env=dict(ex_env, TODO_CHECK_CMD="sleep 3"))
                same_raw = os.path.join(checks, "same", "run.txt")
                for _ in range(50):
                    if os.path.isfile(same_raw) and open(same_raw, encoding="utf-8").read().startswith("start:"):
                        break
                    time.sleep(0.1)
                r = subprocess.run(["bash", "scripts/check.sh", "same"], capture_output=True, text=True, cwd=exw,
                                   env=ex_env, timeout=60)
                live.wait(timeout=60)
                same_lines = open(same_raw, encoding="utf-8").read().splitlines()
                check("sample check.sh: a refused run with the same name (code 3) leaves the live run's raw file whole",
                      (r.returncode, same_lines[0].startswith("start:"), same_lines[-1].startswith("RESULT: PASS")),
                      (3, True, True), "\n".join(same_lines))
                # the same script with [project] language = ru: the raw file's lines are in Russian
                with open(os.path.join(exw, "project.config"), "w", encoding="utf-8") as f:
                    f.write("[project]\nroot = .\nlanguage = ru\n[window]\nrole = coder\n[commands]\n"
                            "stand = scripts/check.sh\n")
                r = subprocess.run(["bash", "scripts/check.sh", "demo-ru"], capture_output=True, text=True, cwd=exw,
                                   env=ex_env, timeout=60)
                ru_lines = open(os.path.join(checks, "demo-ru", "run.txt"), encoding="utf-8").read().splitlines()
                check("sample check.sh (ru): «начало:» … «ИТОГ: PASS»", r.returncode == 0
                      and ru_lines[0].startswith("начало:") and ru_lines[1].startswith("дерево:")
                      and ru_lines[-1].startswith("ИТОГ: PASS"), True, ru_lines[0] + " | " + ru_lines[-1])
                r = subprocess.run(["bash", "scripts/check.sh", "hang-ru"], capture_output=True, text=True, cwd=exw,
                                   env=dict(ex_env, TODO_CHECK_CMD="sleep 60", TODO_LIMIT_SEC="1"), timeout=60)
                last = open(os.path.join(checks, "hang-ru", "run.txt"), encoding="utf-8").read().splitlines()[-1]
                check("sample check.sh (ru): the run hung → «ИТОГ: ПРЕДЕЛ ВРЕМЕНИ», code 124", r.returncode == 124
                      and last.startswith("ИТОГ: ПРЕДЕЛ ВРЕМЕНИ"), True, last + r.stderr)
                os.remove(os.path.join(exw, ".two-windows", "plugin.path"))
                r = subprocess.run(["bash", "scripts/check.sh", "nolock-ru"], capture_output=True, text=True, cwd=exw,
                                   env=ex_env, timeout=60)
                first = open(os.path.join(checks, "nolock-ru", "run.txt"), encoding="utf-8").read().splitlines()[0]
                check("sample check.sh (ru): no plugin.path → the first line of the raw file is «БЕЗ ЗАМКА»",
                      first.startswith("БЕЗ ЗАМКА:") and "БЕЗ замка" in r.stderr, True, first + r.stderr)

            # the sample run script with a docker stand, examples/fastapi-docker/scripts/check.sh (template repository
            # only). docker is SUBSTITUTED here: a stub writes its arguments to a file. The real docker — not in tests.
            ex_fd = os.path.join(os.path.dirname(os.path.dirname(HOOKS)), "examples", "fastapi-docker")
            if os.path.isfile(os.path.join(ex_fd, "scripts", "check.sh")):
                fdw = os.path.join(home, "w-fd")
                shutil.copytree(ex_fd, fdw, ignore=shutil.ignore_patterns("__pycache__"))
                os.makedirs(os.path.join(fdw, ".two-windows"))
                with open(os.path.join(fdw, "project.config"), "w", encoding="utf-8") as f:
                    f.write("[project]\nroot = .\n[window]\nrole = coder\n[commands]\nstand = scripts/check.sh\n")
                with open(os.path.join(fdw, ".two-windows", "plugin.path"), "w", encoding="utf-8") as f:
                    f.write(os.path.dirname(HOOKS) + "\n")
                stub_dir, calls = os.path.join(base, "fd-bin"), os.path.join(base, "fd-calls.txt")
                os.makedirs(stub_dir)
                with open(os.path.join(stub_dir, "docker"), "w", encoding="utf-8") as f:
                    # like the real one, the stub prints something on every call (it lands in the raw file)
                    f.write(f"#!/usr/bin/env bash\necho \"$*\" >> {calls}\necho \" stub: $1 $2 $3 $4 done\"\n")
                os.chmod(os.path.join(stub_dir, "docker"), 0o755)
                fd_checks = os.path.join(base, "fd-checks")
                fd_env = dict(env_for(home, fdw), FD_CHECKS=fd_checks)
                fd_env["PATH"] = stub_dir + os.pathsep + fd_env["PATH"]

                def fd_calls():
                    return open(calls, encoding="utf-8").read().splitlines() if os.path.isfile(calls) else []

                def fd_reset():
                    if os.path.isfile(calls):
                        os.remove(calls)

                r = subprocess.run(["bash", "scripts/check.sh", "demo"], capture_output=True, text=True, cwd=fdw,
                                   env=fd_env, timeout=60)
                fd_raw = open(os.path.join(fd_checks, "demo", "run.txt"), encoding="utf-8").read().splitlines()
                check("docker sample check.sh: code 0, «start: … stand verify-demo» … «RESULT: PASS»", r.returncode == 0
                      and fd_raw[0].startswith("start:") and "stand verify-demo" in fd_raw[0]
                      and fd_raw[-1].startswith("RESULT: PASS"), True, "\n".join(fd_raw) + r.stderr)
                check("docker sample check.sh: the stand's removal is written BEFORE the RESULT line (RESULT is last)",
                      [n for n, line in enumerate(fd_raw) if "stub: compose -p verify-demo down" in line] == [len(fd_raw) - 2],
                      True, "\n".join(fd_raw[-4:]))
                check("docker sample check.sh: up → checks inside the container → down, all for verify-demo", fd_calls(),
                      ["compose -p verify-demo up -d --build --wait",
                       "compose -p verify-demo exec -T api python -m unittest -v tests.test_api",
                       "compose -p verify-demo down -v --remove-orphans"])
                check("docker sample check.sh: the lock is released after the run",
                      os.path.exists(os.path.join(fdw, ".two-windows", "stand.lock")), False)
                fd_reset()
                r = subprocess.run(["bash", "scripts/check.sh", "fail"], capture_output=True, text=True, cwd=fdw,
                                   env=dict(fd_env, FD_CHECK_CMD="false"), timeout=60)
                last = open(os.path.join(fd_checks, "fail", "run.txt"), encoding="utf-8").read().splitlines()[-1]
                check("docker sample check.sh: the check failed → «RESULT: FAIL», the stand is still removed",
                      (r.returncode != 0, last.startswith("RESULT: FAIL"), fd_calls()),
                      (True, True, ["compose -p verify-fail down -v --remove-orphans"]), last + r.stderr)
                fd_reset()
                r = subprocess.run(["bash", "scripts/check.sh", "keep"], capture_output=True, text=True, cwd=fdw,
                                   env=dict(fd_env, FD_CHECK_CMD="true", FD_KEEP="1"), timeout=60)
                check("docker sample check.sh: FD_KEEP=1 → the stand is not removed", (r.returncode, fd_calls()), (0, []))
                check("docker sample check.sh: a run name with other characters → code 2, docker is not called",
                      (subprocess.run(["bash", "scripts/check.sh", "A_b"], capture_output=True, text=True, cwd=fdw,
                                      env=fd_env, timeout=60).returncode, fd_calls()), (2, []))
                # a second run while the first is alive: refused, and it does not remove the first run's stand
                first_run = subprocess.Popen(["bash", "scripts/check.sh", "one"], cwd=fdw, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL, env=dict(fd_env, FD_CHECK_CMD="sleep 4"))
                for _ in range(50):
                    if os.path.exists(os.path.join(fdw, ".two-windows", "stand.lock")):
                        break
                    time.sleep(0.1)
                r = subprocess.run(["bash", "scripts/check.sh", "one"], capture_output=True, text=True, cwd=fdw,
                                   env=fd_env, timeout=60)
                check("docker sample check.sh: a second run while the first is alive → code 3, no docker call at all",
                      (r.returncode, fd_calls()), (3, []), r.stderr)
                first_run.wait(timeout=60)
                check("docker sample check.sh: the first run then ends by itself and removes its own stand",
                      (first_run.returncode, fd_calls()), (0, ["compose -p verify-one down -v --remove-orphans"]))
                one_raw = open(os.path.join(fd_checks, "one", "run.txt"), encoding="utf-8").read().splitlines()
                check("docker sample check.sh: the refused run left the live run's raw file whole («start:» … «RESULT:»)",
                      (one_raw[0].startswith("start:"), one_raw[-1].startswith("RESULT: PASS")), (True, True),
                      "\n".join(one_raw))
                with open(os.path.join(exw, "project.config"), "w", encoding="utf-8") as f:
                    f.write("[project]\nroot = .\n[window]\nrole = coder\n[commands]\nstand = scripts/check.sh\n")
                r = subprocess.run(["bash", "scripts/check.sh", "nolock"], capture_output=True, text=True, cwd=exw,
                                   env=ex_env, timeout=60)
                first = open(os.path.join(checks, "nolock", "run.txt"), encoding="utf-8").read().splitlines()[0]
                check("sample check.sh: no plugin.path → the first line of the raw file is «NO LOCK»",
                      first.startswith("NO LOCK:") and "WITHOUT the stand lock" in r.stderr, True, first + r.stderr)

            # the run limit: [stand] timeout_min
            check("lock.py limit: 1800 s by default", lockpy("limit").stdout.strip(), "1800")
            with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
                f.write(st_cfg + "[stand]\ntimeout_min = 2\n")
            check("lock.py limit: timeout_min = 2 → 120 s", lockpy("limit").stdout.strip(), "120")
            pr = start_run()
            text = open(st_lock, encoding="utf-8").read()
            check("lock alive: state shows «идёт … мин, предел 2 мин»", "предел 2 мин" in lockpy("state").stdout, True)
            with open(st_lock, "w", encoding="utf-8") as f:
                f.write(re.sub(r"date=.*", "date=2000-01-01 00:00:00", text))
            out = lockpy("state").stdout
            check("lock alive longer than the limit: «ПРЕДЕЛ ПРЕВЫШЕН», the lock holds", "ПРЕДЕЛ ПРЕВЫШЕН" in out
                  and sg("Write", src)[0] == 2, True, out)
            end_run(pr)
            for bad in ("abc", "0", "-5"):
                with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
                    f.write(st_cfg + f"[stand]\ntimeout_min = {bad}\n")
                check(f"[stand] timeout_min = {bad} → everything stops", sg(B, "ls")[0], 2)
            with open(os.path.join(st, "project.config"), "w", encoding="utf-8") as f:
                f.write(st_cfg)
        finally:
            os.environ["PATH"] = old_path
            with open(stopf, "w"):
                pass

        # ---- SendMessage: the first line is a label (both roles) ----
        def send(window, message=None, **extra):
            ti = dict(extra, to="peer")
            if message is not None:
                ti["message"] = message
            return run(GUARD, home, window, {"tool_name": "SendMessage", "tool_input": ti, "cwd": window,
                                             "session_id": "S1"})
        for role in ("coder", "tz"):
            w = win[role]
            check(f"{role}: a message with a label → pass", send(w, "[ПЛАН] экспорт: 2 файла")[0], 0)
            check(f"{role}: a label after spaces in the first line → pass", send(w, "  [ГОТОВО] шаг 1")[0], 0)
            check(f"{role}: a label of the other built-in set → pass", send(w, "[DONE] step 1")[0], 0)
            rc, out = send(w, "экспорт: 2 файла")
            check(f"{role}: a message without a label → stop", rc, 2, out)
            check(f"{role}: the stop text names the labels", "[БЛОКЕР]" in out, True, out)
            check(f"{role}: a label not in the first line → stop", send(w, "привет\n[ПЛАН] экспорт")[0], 2)
            check(f"{role}: a label not at the start of the line → stop", send(w, "вот [ПЛАН] экспорт")[0], 2)
            check(f"{role}: an unknown label → stop", send(w, "[СРОЧНО] экспорт")[0], 2)
            check(f"{role}: an empty message → stop", send(w, "")[0], 2)
            check(f"{role}: only spaces and line breaks → stop", send(w, " \n\n ")[0], 2)
            check(f"{role}: no text and no subscription → stop", send(w)[0], 2)
            check(f"{role}: no text, an idle subscription → pass", send(w, notify_when_idle=True)[0], 0)
            check(f"{role}: a subscription with text but no label → stop", send(w, "жду", notify_when_idle=True)[0], 2)

        # ---- truth.py (Stop): an unverified claim does not reach the human ----
        TRUTH = os.path.join(HOOKS, "truth.py")

        def transcript(name, turns):
            """turns: a list of ("human", text) | ("tool", name) | ("text", text) | ("result", "") — JSONL as Claude
            Code writes it."""
            path = os.path.join(base, f"tr-{name}.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                for kind, val in turns:
                    if kind == "human":
                        e = {"type": "user", "message": {"role": "user", "content": val}}
                    elif kind == "meta":
                        e = {"type": "user", "isMeta": True, "message": {"role": "user", "content": val}}
                    elif kind == "result":
                        e = {"type": "user", "message": {"role": "user", "content": [
                            {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}
                    elif kind == "tool":
                        e = {"type": "assistant", "message": {"role": "assistant", "content": [
                            {"type": "tool_use", "id": "t1", "name": val, "input": {}}]}}
                    else:
                        e = {"type": "assistant", "message": {"role": "assistant", "content": [
                            {"type": "text", "text": val}]}}
                    f.write(json.dumps(e, ensure_ascii=False) + "\n")
            return path

        def truth(window, msg, turns, active=False, name="t"):
            return run(TRUTH, home, window, {"hook_event_name": "Stop", "stop_hook_active": active,
                                             "last_assistant_message": msg,
                                             "transcript_path": transcript(name, turns) if turns is not None
                                             else os.path.join(base, "no-such-file.jsonl")})

        human = [("human", "поставь плагин")]
        cases_t = [
            ("«установлен» with no tools → stop", proj, "Плагин установлен для этой папки.", human, False, 2),
            ("with Bash in the turn → pass", proj, "Плагин установлен.", human + [("tool", "Bash"), ("result", "")], False, 0),
            ("only Write in the turn → stop", proj, "Файл исправлен.", human + [("tool", "Write"), ("result", "")], False, 2),
            ("mcp__…get… → a check", proj, "Тесты прошли.", human + [("tool", "mcp__db__get_rows")], False, 0),
            ("mcp__…send… → not a check", proj, "Тесты прошли.", human + [("tool", "mcp__chat__send")], False, 2),
            ("the hedge «не проверял» → pass", proj, "Не проверял, установлен ли плагин.", human, False, 0),
            ("«со слов» → pass", proj, "Со слов Кодера, тесты прошли.", human, False, 0),
            ("the conditional «если» → pass", proj, "Если тесты прошли — готово.", human, False, 0),
            ("«Готово. Если нужно — …» → stop (the first sentence)", proj, "Готово. Если нужно — скажите.", human,
             False, 2),
            ("«должно работать» → pass", proj, "Должно работать после перезапуска.", human, False, 0),
            ("a question → pass", proj, "Плагин установлен?", human, False, 0),
            ("inside ``` → pass", proj, "Команда:\n```\necho установлен\n```", human, False, 0),
            ("`code` → pass", proj, "Ищите строку `PASS` в выводе.", human, False, 0),
            ("a tool of the previous turn does not count → stop", proj, "Всё работает.",
             [("human", "a"), ("tool", "Bash"), ("result", ""), ("text", "x"), ("human", "b")], False, 2),
            ("another window's message (isMeta) is a turn start → stop", proj, "Тесты прошли.",
             [("human", "a"), ("tool", "Bash"), ("result", ""), ("meta", "Another Claude session sent a message")],
             False, 2),
            ("tool_result does not count as the human's message", proj, "Тесты прошли.",
             human + [("tool", "Bash"), ("result", ""), ("text", "ещё")], False, 0),
            ("stop_hook_active → do not hold, a note", proj, "Плагин установлен.", human, True, 0),
            ("no claims → pass", proj, "Какое окно настраиваем: ТЗ или Кодер", human, False, 0),
            ("only Write in the turn: «Файл сохранён.» → stop", proj, "Файл сохранён.",
             human + [("tool", "Write"), ("result", "")], False, 2),
            ("an indirect question with «ли» and advice → pass", proj,
             "Запустите `claude plugin list` — там видно, установлен ли.", human, False, 0),
            ("an imperative at the start → pass", proj, "Посмотрите вывод: там видно, что задеплоено.", human, False, 0),
            ("en: whether → pass", en, "It is unclear whether the plugin is installed.", human, False, 0),
            ("en: the imperative run → pass", en, "Run claude plugin list to see what is installed.", human, False, 0),
            ("en: «installed» → stop", en, "The plugin is installed.", human, False, 2),
            ("en: «not verified … installed» → pass", en, "I have not verified whether it is installed.", human,
             False, 0),
            ("en window: the Russian «установлен» is not in the set → pass", en, "Плагин установлен.", human, False, 0),
            ("no config: both sets", nocfg, "The plugin is installed.", human, False, 2),
        ]
        for name, window, msg, turns, active, want in cases_t:
            rc, out = truth(window, msg, turns, active, name=str(len(results)))
            check(f"truth: {name}", rc, want, out)
            if active:
                check("truth: stop_hook_active → the note additionalContext", "additionalContext" in out, True, out)
        # the "not checked" block and comparisons (a false stop from the from-scratch run) — but a bare
        # "is not installed" is still held
        for name, window, msg, want in (
                ("the raw phrase from that stop: a Not checked block + «is not the same as»", en,
                 "**Not checked / according to others:**\n- Being loaded with   is not the same as being installed.", 0),
                ("«Not checked:» + «Deploy is done.» in the same block → pass", en, "Not checked:\nDeploy is done.", 0),
                ("the same line after an empty one → stop", en, "Not checked: the logs.\n\nDeploy is done.", 2),
                ("a heading not at the start of a line is not a block → stop", en, "Earlier I wrote not checked:\nDeploy is done.", 2),
                ("after the block — the section «Checked myself» → stop", en,
                 "- Not checked: logs\n**Checked myself:** the plugin is installed.", 2),
                ("a bare «is not installed» → stop", en, "The plugin is not installed.", 2),
                ("a bare «не установлен» → stop", proj, "Плагин не установлен.", 2),
                # a heading that says "nothing" opens no block: the text after it is checked as ordinary text
                ("«Not checked: nothing, deploy is done.» → stop", en, "Not checked: nothing, deploy is done.", 2),
                ("«**Not checked:** none. Deploy is done.» → stop", en, "**Not checked:** none. Deploy is done.", 2),
                ("«Not checked: nothing.» + a claim on the next line → stop", en,
                 "- Not checked: nothing.\n- The plugin is installed.", 2),
                ("«Not checked: nothing.» alone → pass", en, "Not checked: nothing.", 0),
                ("«Not checked: everything is checked, tests passed» → stop", en,
                 "Not checked: everything is checked, tests passed.", 2),
                ("en: a heading + a real list → pass", en, "Not checked:\n- the logs\n- deploy is done", 0),
                ("en: a heading with a real item on the same line → pass", en, "Not checked: the logs, deploy is done.", 0),
                ("«Не проверял: ничего, деплой прошёл.» → stop", proj, "Не проверял: ничего, деплой прошёл.", 2),
                ("«**Не проверял:** ничего. Деплой прошёл.» → stop", proj, "**Не проверял:** ничего. Деплой прошёл.", 2),
                ("«Не проверял: всё проверено, тесты прошли.» → stop", proj, "Не проверял: всё проверено, тесты прошли.", 2),
                ("«Не проверял: ничего.» alone → pass", proj, "Не проверял: ничего.", 0),
                ("ru: a heading + a real list → pass", proj, "Не проверял:\n- логи\n- деплой прошёл", 0),
                ("ru: a heading with a real item on the same line → pass", proj, "Не проверял: логи, деплой прошёл.", 0),
                ("ru: «не то же, что» → pass", proj, "Загружен — не то же, что установлен.", 0),
                ("ru: the block «Не проверял / со слов» → pass", proj, "**Не проверял / со слов:**\n- тесты прошли (со слов Кодера)\n- деплой сделан", 0)):
            rc, out = truth(window, msg, human, name=f"nc-{len(results)}")
            check(f"truth: {name}", rc, want, out)
        rc, out = truth(en, "The plugin is installed.", human, name="en-msg")
        check("truth: en window → the stop text is in English", "The reply states" in out, True, out)
        rc, out = truth(proj, "Плагин установлен.", human, name="ru-msg")
        check("truth: ru window → the stop text is in Russian", "В ответе есть утверждение" in out, True, out)

        # word forms: each one is a claim (a turn with no tools → stop)
        forms_ru = ["установлен", "установлена", "установлено", "установлены", "работает", "работают", "работало",
                    "готово", "готова", "проверено", "проверена", "проверил", "проверила", "прошли", "прошёл", "прошло",
                    "прошла", "PASS", "задеплоен", "задеплоено", "задеплоил", "сохранён", "сохранена", "сохранено",
                    "сохранил", "закоммичен", "закоммичено", "закоммитил", "исправлен", "исправлено", "исправил"]
        for w in forms_ru:
            rc, out = truth(proj, f"Всё {w} сейчас.", human, name=f"f-{w}")
            check(f"truth ru: «{w}» → stop", rc, 2, out)
        for w in ["installed", "works", "working", "done", "verified", "passed", "PASS", "deployed", "saved",
                  "committed", "fixed"]:
            rc, out = truth(en, f"Everything {w} now.", human, name=f"e-{w}")
            check(f"truth en: «{w}» → stop", rc, 2, out)
        rc, out = truth(en, "To install it, write deploy as one message.", human, name="e-instr")
        check("truth en: an instruction with bare install/deploy → pass", rc, 0, out)
        tlog = os.path.join(proj, ".two-windows", "truth.log")
        rc, out = truth(proj, "Плагин установлен.", None)
        check("truth: no transcript → pass", rc, 0, out)
        check("truth: no transcript → a line in truth.log", os.path.isfile(tlog), True)
        broken = os.path.join(base, "tr-broken.jsonl")
        with open(broken, "w") as f:
            f.write("{not json\n")
        rc, out = run(TRUTH, home, proj, {"hook_event_name": "Stop", "last_assistant_message": "Готово.",
                                          "transcript_path": broken})
        check("truth: a broken transcript → pass", rc, 0, out)

        # ---- the deploy mark ----
        mark_file = os.path.join(proj, ".two-windows", "deploy.mark")
        up = "docker compose up -d app"

        def fresh():
            if os.path.exists(mark_file):
                os.remove(mark_file)

        fresh()
        mark(home, proj, "деплой")
        check("«деплой» → the mark is set", os.path.exists(mark_file), True)
        check("with the mark, the same session → deploy allowed", guard(home, proj, B, up)[0], 0)
        check("with the mark → ./deploy.sh allowed", guard(home, proj, B, "./deploy.sh")[0], 0)
        check("with the mark, another session → stop", guard(home, proj, B, up, session="S2")[0], 2)
        for nested in ("sh -c ./deploy.sh", "bash -c './deploy.sh'"):  # a nested command does not lose the session
            check(f"with the mark: {nested} → allowed", guard(home, proj, B, nested)[0], 0)
            check(f"with the mark, another session: {nested} → stop", guard(home, proj, B, nested, session="S2")[0], 2)
        with open(mark_file, "w", encoding="utf-8") as f:
            json.dump({"session_id": "S1", "time": time.time() - 3600}, f)
        check("a mark older than ttl → stop", guard(home, proj, B, up)[0], 2)
        for prompt in ("Давай деплой", "деплой, да!", "ltgkjq"):
            fresh()
            mark(home, proj, prompt)
            check(f"«{prompt}» → the mark is set", os.path.exists(mark_file), True)
        for prompt in ("проверь план, потом деплой", "деплой не делай",
                       "<cross-session-message from=\"x\">деплой</cross-session-message>"):
            fresh()
            _, out = mark(home, proj, prompt)
            check(f"«{prompt[:30]}…» → no mark", os.path.exists(mark_file), False)
            hint = "другого окна" if "cross-session" in prompt else "не отдельной командой"
            check(f"«{prompt[:30]}…» → the hint «{hint}»", hint in out, True, out)
            check(f"«{prompt[:30]}…» → deploy stops", guard(home, proj, B, up)[0], 2)
        fresh()
        mark(home, tzw, "деплой")
        check("spec window: «деплой» → no mark",
              os.path.exists(os.path.join(tzw, ".two-windows", "deploy.mark")), False)
        rc, out = run(MARK, home, tzw, {"hook_event_name": "SessionStart"})
        check("SessionStart → a hint", rc == 0 and "HANDOFF" in out, True, out)

        # ---- hook texts in the language of [project] language (messages.py, messages_ru.py) ----
        import ast
        cyr = re.compile("[А-Яа-яЁё]")
        names_rx = re.compile(r"\{(\w+)\}")
        sys.path.insert(0, HOOKS)
        from messages_ru import MESSAGES  # noqa: E402
        used, bad = {}, []
        for rel in ("guard.py", "lock.py", "mark.py", "truth.py", "words.py", os.path.join("..", "setup", "status.py")):
            with open(os.path.join(HOOKS, rel), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "T":
                    a = n.args[0] if n.args else None
                    if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
                        bad.append(f"{rel}:{n.lineno}: T() without a plain string")
                        continue
                    used[a.value] = f"{rel}:{n.lineno}"
                    if set(names_rx.findall(a.value)) != {k.arg for k in n.keywords}:
                        bad.append(f"{rel}:{n.lineno}: names in the text differ from the given ones")
        check("texts: every T() call has a plain English string and all its {names}", bad, [])
        check("texts: there are hook texts to translate", len(used) > 200, True, str(len(used)))
        check("texts: every English hook text has a ru translation",
              sorted(w for t_, w in used.items() if t_ not in MESSAGES), [])
        check("texts: the ru translation keeps the same {names}",
              sorted(w for t_, w in used.items()
                     if t_ in MESSAGES and set(names_rx.findall(t_)) != set(names_rx.findall(MESSAGES[t_]))), [])
        check("texts: no Cyrillic in the English texts", sorted(w for t_, w in used.items() if cyr.search(t_)), [])
        check("texts: messages_ru.py has no entry the code does not use",
              sorted(t_[:60] for t_ in MESSAGES if t_ not in used), [])
        for rel in ("guard.py", "lock.py", "mark.py"):  # nothing is printed past T() (truth.py holds word patterns)
            with open(os.path.join(HOOKS, rel), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            docs = {n.body[0].value.lineno for n in ast.walk(tree)
                    if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(n)}
            left = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and len(cyr.findall(n.value)) > 8 and n.lineno not in docs
                    and getattr(n, "end_lineno", n.lineno) not in docs]
            check(f"texts: {rel} has no Russian sentence outside messages_ru.py", left, [])

        def lang_window(name, language, role="coder"):
            d = os.path.join(home, name)
            os.makedirs(os.path.join(d, "src"), exist_ok=True)
            with open(os.path.join(d, "project.config"), "w", encoding="utf-8") as f:
                f.write("[project]\nroot = .\n" + (f"language = {language}\n" if language else "")
                        + f"[window]\nrole = {role}\n[commands]\ndeploy = ./deploy.sh\n"
                        + ("" if language in ("", "en", "ru") else
                           "[words]\ndeploy = deploy\nok = ok\nallow = mumkin\nyes = ha\nsave = saqla\nrestore = tikla\n"))
            return d

        stops = [(W, "src/app.py"), (B, "cat ~/other/secret.txt"), (B, "git push --force origin main"),
                 (B, "./deploy.sh"), (B, "docker run --rm alpine true"), (B, "ssh user@192.0.2.1"),
                 (B, "git reset --hard HEAD~1"), (B, "python3 -m py_compile src/app.py"), (B, "cd .. && ls"),
                 (B, "rm project.config"), (B, "echo 'unbalanced")]
        for name, language, want_ru in (("lang-en", "en", False), ("lang-none", "", False), ("lang-uz", "uz", False),
                                        ("lang-ru", "ru", True)):
            d = lang_window(name, language)
            outs = []
            for tool, inp in stops:
                rc, out = guard(home, d, tool, inp)
                check(f"language {language or 'not set'}: {inp[:30]} → stop", rc, 2, out)
                outs.append(out)
            text = "\n".join(outs)
            if want_ru:
                check("language ru: every stop is in Russian", all(cyr.search(o) for o in outs)
                      and "остановлено" in text and "stopped" not in text, True, text[:300])
            else:
                check(f"language {language or 'not set'}: stops are in English, no Cyrillic",
                      "stopped" in text and not cyr.search(text), True, text[:300])
        d_en, d_ru = os.path.join(home, "lang-en"), os.path.join(home, "lang-ru")
        rc, out = guard(home, d_en, W, "src/app.py")
        check("language en: the stop names the reason (plan file list) and the human's word «ok»",
              "there is no plan file list" in out and "«ok»" in out, True, out)
        rc, out = guard(home, d_ru, W, "src/app.py")
        check("language ru: the same stop — «нет списка файлов плана», the word «ок»",
              "нет списка файлов плана" in out and "«ок»" in out, True, out)
        rc, out = run(GUARD, home, d_en, {"tool_name": "SendMessage", "tool_input": {"message": "no label"}, "cwd": d_en})
        check("language en: a message without a label → stop names the English labels",
              rc == 2 and "[SPEC]" in out and "no label in the first line" in out and not cyr.search(out), True, out)
        for d, want in ((d_en, "Session start"), (d_ru, "Начало сессии")):
            rc, out = run(MARK, home, d, {"hook_event_name": "SessionStart"})
            check(f"mark.py SessionStart: «{want}»", want in out, True, out)
        _, out = mark(home, d_en, "check the plan, then deploy")
        check("language en: mark.py hint «not a separate message», no Cyrillic",
              "not a separate message" in out and not cyr.search(out), True, out)
        mark(home, d_en, "deploy")
        check("language en: «deploy» → the deploy mark is set",
              os.path.exists(os.path.join(d_en, ".two-windows", "deploy.mark")), True)
        with open(os.path.join(d_en, "project.config"), "a", encoding="utf-8") as f:
            f.write("[oops]\n")
        rc, out = guard(home, d_en, B, "ls")
        check("language en: a broken config → the reason in English", rc == 2 and "unknown section [oops]" in out
              and not cyr.search(out), True, out)
        bad_ru = lang_window("lang-ru-bad", "ru")
        with open(os.path.join(bad_ru, "project.config"), "a", encoding="utf-8") as f:
            f.write("[oops\n")
        rc, out = guard(home, bad_ru, B, "ls")
        check("language ru: a config that does not parse → the reason still in Russian",
              rc == 2 and "project.config не читается" in out, True, out)
        # no project.config (setup mode): the language comes from the locale; unknown or C → English
        nolang = os.path.join(home, "lang-setup")
        os.makedirs(nolang)
        for locale, want in (("ru_RU.UTF-8", "ещё не настроен"), ("en_US.UTF-8", "is not set up in this folder yet"),
                             ("C.UTF-8", "is not set up in this folder yet"), ("", "is not set up in this folder yet"),
                             ("de_DE.UTF-8", "is not set up in this folder yet")):
            LOCALE[0] = locale
            try:
                rc, out = guard(home, nolang, B, "ls")
                _, hello = run(MARK, home, nolang, {"hook_event_name": "SessionStart"})
            finally:
                LOCALE[0] = "ru_RU.UTF-8"
            check(f"setup mode, locale «{locale}»: guard → «{want}»", rc == 2 and want in out, True, out)
            check(f"setup mode, locale «{locale}»: mark.py greeting in the same language",
                  bool(cyr.search(hello)) == locale.startswith("ru") and "/xursa-two-windows:start" in hello, True, hello)
        # lock.py and status.py speak the config's language too
        status_py = os.path.join(os.path.dirname(HOOKS), "setup", "status.py")
        for d, lock_want, status_want in ((os.path.join(home, "lang-none"), "stand lock: none", "window folder"),
                                          (d_ru, "замок стенда: none", "папка окна")):
            r = subprocess.run([sys.executable, "-B", os.path.join(HOOKS, "lock.py"), "state"], capture_output=True,
                               text=True, env=env_for(home, d), cwd=d, timeout=20)
            check(f"lock.py state: «{lock_want}»", r.returncode == 0 and lock_want in r.stdout, True, r.stdout + r.stderr)
            r = subprocess.run([sys.executable, "-B", status_py], capture_output=True, text=True,
                               env=env_for(home, d), cwd=d, timeout=120)
            check(f"status.py: «{status_want}»", r.returncode == 0 and status_want in r.stdout
                  and bool(cyr.search(r.stdout)) == (d == d_ru), True, r.stdout + r.stderr)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    fails = [r for r in results if not r[1]]
    for name, _, detail in fails:
        print(f"FAIL {name} — {detail}")
    print(f"{'FAIL' if fails else 'PASS'} {len(results) - len(fails)}/{len(results)}"
          + (f" (FAIL = {len(fails)})" if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
