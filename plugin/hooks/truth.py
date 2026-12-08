#!/usr/bin/env python3
"""truth.py — the Stop hook "claim check": an unverified claim about state does not reach the human.

The format follows the Claude Code docs (https://code.claude.com/docs/en/hooks, section Stop: "Stop input", "Stop
decision control"): the answer's text — from last_assistant_message; the turn's tools — from transcript_path
(JSONL); exit 2 — Claude gets stderr as the reason to continue; stop_hook_active = true — already continuing
because of a stop hook.

The rule: the answer has a claim word (words.py CLAIMS: "installed", "works", "passed", «установлен», …), the same
sentence has no hedge (HEDGES: "not verified", "according to", "if", «не проверял», …), the sentence is neither a
question nor code — and this turn (after the human's last message) had no checking tool at all (Bash, Read, Grep,
Glob, LS, WebFetch, mcp__…read/get/list/query/search…) → exit 2 with the reason.
No looping: with stop_hook_active it does not hold a second time — only a note (additionalContext).
This is help, not a boundary: a broken transcript or an error of the hook itself — do NOT block, a line goes to
.two-windows/truth.log.
A limit (honestly): the hook sees words from the list and whether the turn HAD a tool, not whether that tool
checked the very thing.
"""
import json
import os
import re
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from messages import T  # noqa: E402 — texts in the language of [project] language
from words import CLAIMS, HEDGES, IMPERATIVE  # noqa: E402

CHECK_TOOLS = {"Bash", "Read", "Grep", "Glob", "LS", "WebFetch"}
MCP_READ = re.compile(r"read|get|list|query|search", re.I)
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
LABELS = re.compile(r"проверил сам\s*:|checked myself\s*:|не проверял\s*/\s*со слов\s*:", re.I)


# the "not checked" block: the heading — only at the START of a line (after -, *, #, >, **); everything up to an
# empty line or the next section heading is marked as unverified and does not count as a claim
# (the patterns below hold the words of both built-in languages, ru and en)
NOT_CHECKED = re.compile(r"^\s*(?:[-*#>]+\s*)*(?:\*\*)?\s*(?:не проверял\w*|не проверено|со слов|not checked|"
                         r"not verified|according to)(?!\w)", re.I)
# "Not checked: nothing, deploy is done" — the heading says nothing was left unchecked, so it opens no block:
# the text after the heading is checked as ordinary text
NOTHING = re.compile(r"(?<!\w)(?:nothing|none|everything (?:is |was )?(?:checked|verified)|ничего|вс[её] проверено)"
                     r"(?!\w)", re.I)
SECTION = re.compile(r"^\s*(?:[-*#>]+\s*)*(?:\*\*)?\s*(?:проверил сам|checked myself|verified myself|вердикт|verdict|"
                     r"что нужно|what i need)(?!\w)", re.I)


def config_language(env):
    """The window's language from project.config, or None (no config / broken — this is help, not a boundary)."""
    try:
        from guard import load_config
        return load_config(env).get("language", "en")
    except Exception:
        return None


def languages(lang):
    return [lang] if lang in CLAIMS else list(CLAIMS)


def drop_not_checked(text):
    out, inside = [], False
    for ln in text.split("\n"):
        m = NOT_CHECKED.search(ln)
        if m:
            tail = ln[m.end():]
            if NOTHING.search(tail):  # not a block: keep the text after the heading, without the heading itself
                inside = False
                out.append(tail.lstrip(" :*—–-"))
            else:
                inside = True
            continue
        if inside and (not ln.strip() or SECTION.search(ln)):
            inside = False
        if not inside:
            out.append(ln)
    return "\n".join(out)


def sentences(text):
    text = CODE.sub(" ", text or "")
    text = drop_not_checked(text)
    text = LABELS.sub(" ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", text) if s.strip()]


def find_claim(text, langs):
    claims = re.compile(r"(?<!\w)(" + "|".join(c for l in langs for c in CLAIMS[l]) + r")(?!\w)", re.I)
    hedges = re.compile(r"(?<!\w)(" + "|".join(h for l in langs for h in HEDGES[l]) + r")(?!\w)", re.I)
    imperative = re.compile(r"^\W*(" + "|".join(v for l in langs for v in IMPERATIVE[l]) + r")(?!\w)", re.I)
    for s in sentences(text):
        if s.endswith("?") or hedges.search(s) or imperative.search(s):
            continue
        m = claims.search(s)
        if m:
            return m.group(0), s
    return None


def is_human(entry):
    """The start of a turn: type user with text, not a tool result. Other windows' messages and service inserts
    come as user with isMeta — that is a turn start too (checked on a real transcript: boundaries = promptId)."""
    if entry.get("type") != "user":
        return False
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        return not any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content)
    return False


def turn_tools(transcript_path):
    """Names of the tools called after the human's last message."""
    with open(os.path.expanduser(transcript_path), encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]
    last_human = max((i for i, e in enumerate(entries) if is_human(e)), default=-1)
    tools = []
    for e in entries[last_human + 1:]:
        content = (e.get("message") or {}).get("content")
        if e.get("type") == "assistant" and isinstance(content, list):
            tools += [c.get("name", "") for c in content if isinstance(c, dict) and c.get("type") == "tool_use"]
    return tools


def is_check(name):
    return name in CHECK_TOOLS or (name.startswith("mcp__") and bool(MCP_READ.search(name)))


def log(env, text):
    try:
        d = os.path.join(env.get("CLAUDE_PROJECT_DIR") or ".", ".two-windows")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "truth.log"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")
    except OSError:
        pass


def main():
    data = json.load(sys.stdin)
    lang = config_language(os.environ)
    found = find_claim(data.get("last_assistant_message") or "", languages(lang))
    if not found:
        return 0
    word, sentence = found
    try:
        tools = turn_tools(data.get("transcript_path") or "")
    except Exception as e:  # the turn's tools cannot be found out — do not hold, write to the log
        log(os.environ, T("transcript not read ({err}); the claim «{word}» was not checked by the hook",
                          err=f"{type(e).__name__}: {e}", word=word))
        return 0
    if any(is_check(t) for t in tools):
        return 0
    # the text is in the window's language (messages.py): a translation exists — it, otherwise English
    why = T("The reply states «{word}» («{sentence}»), but nothing was checked in this turn (no Bash, Read or "
            "Grep). Check it with a command — or say you did not check / whose words these are.",
            word=word, sentence=sentence[:160])
    again = T("xursa-two-windows: claim not verified (not holding a second time). ")
    head = T("xursa-two-windows (truth rule): ")
    if data.get("stop_hook_active"):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": again + why}},
                         ensure_ascii=False))
        return 0
    print(head + why, file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # help, not a boundary: an error of the hook does not hold the answer
        log(os.environ, T("truth.py: error ({err})", err=f"{type(e).__name__}: {e}"))
        sys.exit(0)
