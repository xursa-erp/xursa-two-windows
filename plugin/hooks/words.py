#!/usr/bin/env python3
"""words.py — the human's key words in their language: the single source for guard.py, mark.py and install.sh.

The [words] section of project.config (each is a comma-separated list, all variants are equal):
  deploy  — the deploy word (as a separate message → the deploy mark)
  ok      — consent to a plan, a commit
  allow   — the "go ahead" for a stand run, a script, a command through "!"
  yes     — confirmation of the installation (/xursa-two-windows:start)
  save    — save the session
  restore — restore the session
  merge   — merge of the task branch into the main one ([branches] mode = on). Optional: for a language without
            a built-in set it may be left out — then a merge goes only by the deploy word
An empty key — the default set for [project] language (ru, en). Another language — the human sets every word.
For install.sh:  python3 words.py [language] [key]  → the words joined by ", " (or an error if there is no set).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from messages import T  # noqa: E402 — texts in the language of [project] language

KEYS = ("deploy", "ok", "allow", "yes", "save", "restore", "merge")
OPTIONAL = ("merge",)  # may be left out for a language without a built-in set
# the ru set also holds the words typed in Latin on a Russian keyboard (the layout was not switched) — a common slip
DEFAULTS = {
    "ru": {"deploy": ["деплой", "ltgkjq"], "ok": ["ок", "ok", "jr"], "allow": ["можно", "vj;yj"],
           "yes": ["да", "lf"], "save": ["сохрани сессию"], "restore": ["восстанови сессию"],
           "merge": ["слей", "cktq"]},
    "en": {"deploy": ["deploy"], "ok": ["ok"], "allow": ["go ahead", "allowed"],
           "yes": ["yes"], "save": ["save session"], "restore": ["restore session"], "merge": ["merge"]},
}
# the "yes" to installation is accepted before a config exists (the language is not known yet): any built-in set
SETUP_YES = sorted({w for lang in DEFAULTS.values() for w in lang["yes"]} | {"да, установить", "установить",
                                                                            "yes, install", "install"})

# Labels of messages between the windows: the first line of a message to the other window starts with one (guard.py).
# A label of any built-in set is accepted: a window's rules may be in one language and its answers in another.
LABELS = {
    "ru": ["[ТЗ]", "[ОК]", "[ПЛАН]", "[ВОПРОС]", "[СТЕНД]", "[ДИФФ]", "[ГОТОВО]", "[БЛОКЕР]"],
    "en": ["[SPEC]", "[OK]", "[PLAN]", "[QUESTION]", "[RUN]", "[DIFF]", "[DONE]", "[BLOCKER]"],
}
ALL_LABELS = tuple(x for lang in sorted(LABELS) for x in LABELS[lang])


def label_of(message):
    """The label at the start of the message's first line, or None."""
    first = (message or "").lstrip("﻿").split("\n", 1)[0].lstrip()
    for x in ALL_LABELS:
        if first.startswith(x):
            return x
    return None


# The Stop hook truth.py: claims about state (regex of word forms) and the hedges that lift a claim in a sentence
CLAIMS = {  # ru — by stems: every word form (сохранён, установлена, работают, прошёл …)
    "ru": [r"установлен\w*", r"работа(?:ет|ют|ло)", r"готов[оа]?", r"провер(?:ено|ен\w*|ил\w*)",
           r"прош(?:ли|[её]л|ло|ла)", r"PASS", r"задеплое?н\w*", r"задеплоил\w*", r"сохран(?:ён\w*|ен\w*|ил\w*)",
           r"закоммич\w*", r"закоммитил\w*", r"исправ(?:лен\w*|ил\w*)"],
    # en — only state and past forms: bare install / deploy / fix … stand in instructions ("To install it, …")
    "en": [r"installed", r"works", r"working", r"done", r"verified", r"passed", r"PASS", r"deployed", r"saved",
           r"committed", r"fixed"],
}
HEDGES = {  # a hedge in the sentence lifts the claim; whether / «ли» — an indirect question
    "ru": [r"не провер\w*", r"со слов", r"предполагаю", r"не знаю", r"проверьте", r"должн\w*", r"если", r"ли",
           r"не то же,? (?:самое,? )?что", r"не значит", r"не означает"],  # comparing notions is not a claim
    "en": [r"not verified", r"not checked", r"according to", r"i assume", r"i don'?t know", r"check", r"should",
           r"if", r"whether", r"is not the same as", r"isn'?t the same as", r"does not mean", r"doesn'?t mean"],
}
# advice or a request: the sentence starts with an imperative verb — not a claim
IMPERATIVE = {
    "ru": [r"запустите", r"посмотрите", r"проверьте", r"откройте", r"наберите", r"выполните"],
    "en": [r"run", r"check", r"see", r"open", r"type"],
}


def split(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def resolve(language, given, legacy_deploy=""):
    """given: {key: the string from the config}. Returns {key: [words]} or ValueError with a clear reason."""
    base = DEFAULTS.get(language)
    out = {}
    for k in KEYS:
        raw = given.get(k, "")
        words = split(raw)
        if raw.strip() and not words:
            raise ValueError(T("[words] {key} = «{raw}» — not a single word", key=k, raw=raw))
        if not words and k == "deploy" and legacy_deploy:
            words = split(legacy_deploy)  # the old key [deploy] word — for compatibility
        if not words and base is None and k in OPTIONAL:
            out[k] = []
            continue
        if not words:
            if base is None:
                raise ValueError(T("[words] {key} is empty, and there is no default set for language «{lang}» — "
                                   "set all [words] ({keys})", key=k, lang=language,
                                   keys=", ".join(x for x in KEYS if x not in OPTIONAL)))
            words = list(base[k])
        out[k] = words
    return out


if __name__ == "__main__":
    lang, key = (sys.argv[1:3] + ["", ""])[:2]
    if lang not in DEFAULTS or key not in KEYS:
        sys.exit(1)
    print(", ".join(DEFAULTS[lang][key]))
