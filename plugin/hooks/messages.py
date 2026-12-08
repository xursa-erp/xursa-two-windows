#!/usr/bin/env python3
"""messages.py — texts of the hooks in the human's language.

The code holds the English text; T() swaps it for the translation from messages_[language].py (a dict
EN text → translated text) when [project] language has one. No module or no entry → the English text.
The language is set once per hook call by guard.load_config():
  - project.config exists → its [project] language (not set → en);
  - no project.config (setup mode) → the locale from the environment (LC_ALL, LC_MESSAGES, LANG), else en.
To add a language: copy messages_ru.py as messages_[code].py and translate the values; keep the {names} in braces.
Standard library only.
"""
import importlib
import re

LANG = "en"
_TABLES = {}
CODE = re.compile(r"[a-z]{2,3}")
IN_CONFIG = re.compile(r"^[ \t]*language[ \t]*[=:][ \t]*([A-Za-z]{2,3})\b", re.M)


def set_language(code):
    global LANG
    code = (code or "").strip().lower()[:3].rstrip("-_")
    LANG = code if CODE.fullmatch(code) else "en"
    return LANG


def from_env(env):
    """Language code from the locale variables (ru_RU.UTF-8 → ru); C, POSIX or nothing → en."""
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        m = re.match(r"([A-Za-z]{2,3})(?:[_.@-]|$)", env.get(key) or "")
        if m and m.group(1).lower() not in ("c", "posix"):
            return m.group(1).lower()
    return "en"


def from_config_text(text):
    """[project] language from the raw text of project.config — works even when the file does not parse."""
    m = IN_CONFIG.search(text or "")
    return m.group(1).lower() if m else "en"


def table(code):
    if code not in _TABLES:
        try:
            _TABLES[code] = dict(importlib.import_module("messages_" + code).MESSAGES)
        except Exception:  # no translation for this language — English
            _TABLES[code] = {}
    return _TABLES[code]


def T(text, /, **kw):
    """The text in the current language; {names} are filled from kw (no kw — the text is returned as is).
    The text is positional-only, so any name — even {text} — may be used inside it."""
    if LANG != "en":
        text = table(LANG).get(text, text)
    return text.format(**kw) if kw else text
