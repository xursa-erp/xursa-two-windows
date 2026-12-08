#!/usr/bin/env bash
# install.sh — set up a window folder for the "two windows" template. The human runs it — or the window in setup
# mode, after their "yes" (/xursa-two-windows:start; the hook lets through exactly this command, for this folder only).
#
#   install.sh --role coder --project ~/todo --peer ~/todo-spec [--name todo] [--owner Name] [more options]
#   install.sh --role spec --window ~/todo-spec --project ~/todo [--name todo] [--owner Name] [more options]
#   more options: --language en|ru|…  --test "test command"  --deploy "deploy command"  --deploy-check "check"
#                 --branches on|off (branch mode of the Coder window; not given — on if the project is a git repository)
#
# What it does (existing files are NOT overwritten):
#   - project.config from project.config.example: role, name, owner, root, peer and the given options filled in;
#     peer — the other window's folder: for the spec window — the project, for the Coder window — the spec
#     window's folder (--peer);
#   - the window's files and this script's messages — in the --language language if a translation exists
#     (windows/[language]/, templates/[language]/), otherwise English;
#   - the window's CLAUDE.md from windows/[role]/CLAUDE.md.tpl; if CLAUDE.md already exists — writes
#     CLAUDE.two-windows.md and suggests the line @CLAUDE.two-windows.md for your CLAUDE.md;
#   - starting files: spec window — HANDOFF.md, FINDINGS.md (NAHODKI.md in a Russian setup); Coder window —
#     task_plan.md, decisions.md;
#   - removes the "yes" mark for the installation (.two-windows/setup.mark): one "yes" — one installation;
#   - prints how to install the plugin (only --scope local) and start the window.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"          # plugin/setup
PLUGIN="$(cd "$HERE/.." && pwd)"               # plugin
REPO="$(cd "$PLUGIN/.." && pwd)"               # template root (if the plugin is taken from the repository)
ROLE="" WINDOW="" PROJECT="" NAME="" OWNER="" PEER=""
LANGUAGE="" TEST_CMD="" DEPLOY_CMD="" CHECK_CMD="" BRANCHES=""
declare -A WORD=()   # --word-deploy, --word-ok, --word-allow, --word-yes, --word-save, --word-restore, --word-merge

# messages: t "English" "Russian" — Russian when --language ru, English otherwise
t() { if [ "${LANGUAGE:-en}" = ru ]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }
say() { t "$1" "$2"; echo; }
die() { echo "install.sh: $(t "$1" "$2")" >&2; exit 1; }
usage() { sed -n '5,8p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --role) ROLE="${2:-}"; shift 2 ;;
    --window) WINDOW="${2:-}"; shift 2 ;;
    --project) PROJECT="${2:-}"; shift 2 ;;
    --name) NAME="${2:-}"; shift 2 ;;
    --owner) OWNER="${2:-}"; shift 2 ;;
    --peer) PEER="${2:-}"; shift 2 ;;
    --language) LANGUAGE="${2:-}"; shift 2 ;;
    --test) TEST_CMD="${2:-}"; shift 2 ;;
    --deploy) DEPLOY_CMD="${2:-}"; shift 2 ;;
    --deploy-check) CHECK_CMD="${2:-}"; shift 2 ;;
    --branches) BRANCHES="${2:-}"; shift 2 ;;
    --word-deploy|--word-ok|--word-allow|--word-yes|--word-save|--word-restore|--word-merge)
      WORD[${1#--word-}]="${2:-}"; shift 2 ;;
    -h|--help) usage ;;
    *) die "unknown argument «$1» (see --help)" "неизвестный аргумент «$1» (см. --help)" ;;
  esac
done

[ "$ROLE" != tz ] || ROLE=spec   # the old name of the spec window's role — a synonym
case "$ROLE" in spec|coder) ;; *) usage ;; esac
case "$BRANCHES" in ""|on|off) ;; *) die "--branches: on or off, got «$BRANCHES»" "--branches: on или off, получено «$BRANCHES»" ;; esac
# language — any code (ru, en, uz, kk …); a language without a built-in word set (words.py) needs all six --word-*
[ -z "$LANGUAGE" ] || [[ "$LANGUAGE" =~ ^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$ ]] \
  || die "--language: a language code of 2–3 Latin letters (ru, en, uz …), got «$LANGUAGE»" \
         "--language: код языка из 2–3 латинских букв (ru, en, uz …), получено «$LANGUAGE»"
if [ -n "$LANGUAGE" ] && ! python3 -B "$PLUGIN/hooks/words.py" "$LANGUAGE" deploy > /dev/null 2>&1; then
  missing_words=()
  for k in deploy ok allow yes save restore; do [ -n "${WORD[$k]:-}" ] || missing_words+=("--word-$k"); done
  [ ${#missing_words[@]} -eq 0 ] || die "language «$LANGUAGE» has no built-in word set — all six are needed: \
missing ${missing_words[*]} (the human's words in their language; several — comma-separated)" \
    "для языка «$LANGUAGE» нет встроенного набора слов — нужны все шесть: \
не хватает ${missing_words[*]} (слова человека на его языке; несколько — через запятую)"
fi
[ -n "$PROJECT" ] || die "--project is needed — the project code folder" "нужен --project — папка кода проекта"
[ -d "$PROJECT" ] || die "the project folder «$PROJECT» does not exist" "папки проекта «$PROJECT» нет"
PROJECT="$(cd "$PROJECT" && pwd)"
if [ "$ROLE" = coder ]; then
  WINDOW="$PROJECT"
else
  [ -n "$WINDOW" ] || die "the spec window needs its own folder: --window (next to the project, not inside)" \
                          "окну ТЗ нужна своя папка: --window (рядом с проектом, не внутри)"
  NEW_DIR=""; [ -d "$WINDOW" ] || NEW_DIR=1
  mkdir -p "$WINDOW"
  WINDOW_IN="$WINDOW"
  WINDOW="$(cd "$WINDOW" && pwd)"
  case "$WINDOW/" in "$PROJECT"/*)
    [ -n "$NEW_DIR" ] && rmdir "$WINDOW_IN" 2>/dev/null
    die "the spec window's folder is inside the project — the boundary does not work that way" \
        "папка окна ТЗ внутри проекта — так граница не работает";; esac
  case "$PROJECT/" in "$WINDOW"/*)
    die "the project is inside the spec window's folder — the boundary does not work that way" \
        "проект внутри папки окна ТЗ — так граница не работает";; esac
fi
NAME="${NAME:-$(basename "$PROJECT")}"
OWNER="${OWNER:-$(t "the human" "человек")}"
ROOT_VALUE="$PROJECT"
[ "$ROLE" = coder ] && ROOT_VALUE="."
# the other window: for the spec window — the project; for the Coder window — the spec window's folder (--peer, may not exist yet)
if [ "$ROLE" = spec ]; then PEER="$PROJECT"; fi
case "$PEER" in ""|/*) ;; *) PEER="$(pwd)/$PEER" ;; esac

esc() { printf '%s' "$1" | sed 's/[\/&|]/\\&/g'; }  # for a sed replacement

# branch mode — only for the Coder window. Not given: on if the project is a git repository. Main branch: main,
# else master, else the current one (by git commands; not determined — main from the example).
MAIN_BRANCH="main"
if [ "$ROLE" = coder ]; then
  if git -C "$PROJECT" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    [ -n "$BRANCHES" ] || BRANCHES=on
    if git -C "$PROJECT" show-ref --verify --quiet refs/heads/main; then MAIN_BRANCH=main
    elif git -C "$PROJECT" show-ref --verify --quiet refs/heads/master; then MAIN_BRANCH=master
    else MAIN_BRANCH="$(git -C "$PROJECT" symbolic-ref --short -q HEAD || echo main)"; fi
  else
    [ "$BRANCHES" != on ] || die "--branches on: «$PROJECT» is not a git repository (first git init and a first commit)" \
                                 "--branches on: «$PROJECT» — не репозиторий git (сначала git init и первый коммит)"
    BRANCHES=off
  fi
else
  BRANCHES=off
fi

# language of the window's files: a translation exists (windows/[language]/, templates/[language]/,
# project.config.[language].example) — it is used, otherwise English. Language not given — en.
LANG_VALUE="${LANGUAGE:-en}"
TPL_DIR="$HERE/windows"; [ ! -d "$HERE/windows/$LANG_VALUE/$ROLE" ] || TPL_DIR="$HERE/windows/$LANG_VALUE"
FILES_DIR="$HERE/templates"; [ ! -d "$HERE/templates/$LANG_VALUE" ] || FILES_DIR="$HERE/templates/$LANG_VALUE"
EXAMPLE="$HERE/project.config.example"
[ ! -f "$HERE/project.config.$LANG_VALUE.example" ] || EXAMPLE="$HERE/project.config.$LANG_VALUE.example"

KEPT="$(t "exists, left as is" "есть, не трогаю")"
MADE="$(t "created" "создан")"
put() {  # $1 — from, $2 — to; never overwrite
  if [ -e "$2" ]; then
    echo "  $KEPT: $2"
  else
    cp "$1" "$2"
    echo "  $MADE: $2"
  fi
}

echo "$(t "Window" "Окно"): $ROLE → $WINDOW"

# project.config
CFG="$WINDOW/project.config"
if [ -e "$CFG" ]; then
  echo "  $KEPT: $CFG"
else
  # project values: given — written in, not given — EMPTY (the example's sample values do not get into the config)
  opt=()
  opt+=(-e "s|^language = [^#]*|language = $LANG_VALUE   |")
  for kv in "container=" "url=" "test=$TEST_CMD" "deploy_check=$CHECK_CMD" "stand=" "cleanup="; do
    k="${kv%%=*}" v="${kv#*=}"
    opt+=(-e "s|^$k = .*|$k = $(esc "$v")|")
  done
  # deploy is both in [commands] and in [words] — each replacement only inside its own section
  opt+=(-e "/^\[commands\]/,/^\[/ s|^deploy = .*|deploy = $(esc "$DEPLOY_CMD")|")
  for k in "${!WORD[@]}"; do
    opt+=(-e "/^\[words\]/,/^\[/ s|^$k = .*|$k = $(esc "${WORD[$k]}")|")
  done
  opt+=(-e "/^\[branches\]/,/^\[/ s|^mode = [^#]*|mode = $BRANCHES   |")
  opt+=(-e "/^\[branches\]/,/^\[/ s|^main = [^#]*|main = $(esc "$MAIN_BRANCH")   |")
  sed -e "s|~/todo|$(esc "$PROJECT")|g" \
      -e "s|^name = [^#]*|name = $(esc "$NAME")   |" \
      -e "s|^owner = [^#]*|owner = $(esc "$OWNER")   |" \
      -e "s|^root = [^#]*|root = $(esc "$ROOT_VALUE")   |" \
      -e "s|^role = [^#]*|role = $ROLE   |" \
      -e "s|^peer = .*|peer = $(esc "$PEER")|" \
      ${opt[@]+"${opt[@]}"} \
      "$EXAMPLE" > "$CFG"
  echo "  $MADE: $CFG — $(t "check it and fill in what is needed (container, url, commands, forbid)" \
                            "проверьте и при необходимости заполните (container, url, commands, forbid)")"
  [ "$ROLE" != coder ] || echo "  $(t "branch mode: [branches] mode = $BRANCHES, main branch: $MAIN_BRANCH" \
                                      "режим веток: [branches] mode = $BRANCHES, основная ветка: $MAIN_BRANCH")"
  [ -n "$PEER" ] || echo "  $(t "WARNING: [window] peer is empty — write in the spec window's folder, otherwise the window does not know whom to write to" \
                                "ВНИМАНИЕ: [window] peer пуст — впишите папку окна ТЗ, иначе окно не знает, кому писать")"
fi

# CLAUDE.md
words_of() {  # words for CLAUDE.md: given by an option, else the language's set (words.py), else a pointer to the config
  if [ -n "${WORD[$1]:-}" ]; then printf '%s' "${WORD[$1]}"
  else python3 -B "$PLUGIN/hooks/words.py" "$LANG_VALUE" "$1" 2>/dev/null | tr -d '\n' \
    || printf '[%s project.config, [words] %s]' "$(t "see" "см.")" "$1"
  fi
}
render() {
  local subs=() k all
  for k in deploy ok allow yes save restore merge; do
    all="$(words_of "$k")"
    [ -n "$all" ] || [ "$k" != merge ] || all="$(words_of deploy)"   # no merge word — merging goes by the deploy word
    subs+=(-e "s|{{${k^^}_ALL}}|$(esc "$all")|g" -e "s|{{${k^^}}}|$(esc "${all%%,*}")|g")
  done
  sed "${subs[@]}" -e "s|{{LANG}}|$(esc "$LANG_VALUE")|g" \
      -e "s|{{NAME}}|$(esc "$NAME")|g" -e "s|{{OWNER}}|$(esc "$OWNER")|g" \
      -e "s|{{ROOT}}|$(esc "$PROJECT")|g" -e "s|{{MAIN}}|$(esc "$MAIN_BRANCH")|g" -e "s|{{ALLOWED}}|.two-windows/allowed-files.txt|g" \
      "$TPL_DIR/$ROLE/CLAUDE.md.tpl"
}
if [ -e "$WINDOW/CLAUDE.md" ] && head -1 "$WINDOW/CLAUDE.md" | grep -q '^<!-- xursa-two-windows:'; then
  echo "  $KEPT: $WINDOW/CLAUDE.md"
elif [ -e "$WINDOW/CLAUDE.md" ]; then
  if [ -e "$WINDOW/CLAUDE.two-windows.md" ]; then
    echo "  $KEPT: $WINDOW/CLAUDE.two-windows.md"
  else
    render > "$WINDOW/CLAUDE.two-windows.md"
    echo "  $MADE: $WINDOW/CLAUDE.two-windows.md"
  fi
  echo "  $(t "your CLAUDE.md is untouched — add this line at its start:" \
              "ваш CLAUDE.md не тронут — добавьте в его начало строку:")  @CLAUDE.two-windows.md"
else
  render > "$WINDOW/CLAUDE.md"
  echo "  $MADE: $WINDOW/CLAUDE.md"
fi

# starting files
if [ "$ROLE" = spec ]; then
  put "$FILES_DIR/HANDOFF.md" "$WINDOW/HANDOFF.md"
  # the findings file is named by the setup language: FINDINGS.md, in a Russian setup — NAHODKI.md
  for f in FINDINGS.md NAHODKI.md; do [ ! -f "$FILES_DIR/$f" ] || put "$FILES_DIR/$f" "$WINDOW/$f"; done
else
  put "$FILES_DIR/task_plan.md" "$WINDOW/task_plan.md"
  put "$FILES_DIR/decisions.md" "$WINDOW/decisions.md"
  # the project's .gitignore is not edited — only a hint which lines are missing
  missing=() present=()
  for line in project.config .two-windows/; do
    if grep -qxF -e "$line" -e "/$line" "$WINDOW/.gitignore" 2>/dev/null; then present+=("$line"); else missing+=("$line"); fi
  done
  [ ${#present[@]} -eq 0 ] || echo "  $(t "the project's .gitignore already has" "в .gitignore проекта уже есть"): ${present[*]}"
  [ ${#missing[@]} -eq 0 ] || echo "  $(t "worth adding to the project's .gitignore" "в .gitignore проекта стоит добавить"): ${missing[*]}"
  # the window files are not committed by the installer — only a ready line for the human: in branch mode the
  # window itself may commit on the main branch only [coder] always, so CLAUDE.md is the human's to commit
  if git -C "$WINDOW" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    fresh=()
    for f in CLAUDE.md CLAUDE.two-windows.md task_plan.md decisions.md; do
      [ -z "$(git -C "$WINDOW" ls-files --others --exclude-standard -- "$f" 2>/dev/null)" ] || fresh+=("$f")
    done
    if [ ${#fresh[@]} -gt 0 ]; then
      echo "  $(t "the window files are not in git yet — commit them on the main branch yourself (one line):" \
                  "файлы окна ещё не в git — закоммитьте их на основной ветке сами (одна строка):")"
      echo "    git -C $WINDOW add ${fresh[*]} && git -C $WINDOW commit -m \"two-windows window files\""
    fi
  fi
fi

# one "yes" — one installation
rm -f "$WINDOW/.two-windows/setup.mark"

echo
TMUX_CMD="tmux new -A -s $(basename "$WINDOW") -c $WINDOW claude"
CACHE="$(cd "$HOME" 2>/dev/null && pwd)/.claude/plugins"
say "Starting the window (CLAUDE.md is picked up at start — restart a window that is already open):" \
    "Запуск окна (CLAUDE.md подхватывается при старте — уже открытое окно перезапустить):"
case "$PLUGIN/" in
  "$CACHE"/*)
    echo "  $TMUX_CMD"
    say "  This installer is from Claude Code's plugin cache (the plugin is installed through a marketplace)." \
        "  Этот установщик — из кэша плагинов Claude Code (плагин установлен через marketplace)."
    say "  Which folders it is enabled for is unknown — check: claude plugin list." \
        "  Для каких папок он включён — не знаю, проверьте: claude plugin list."
    say "  It needs --scope local (window folders only): at user level the guard would get in the way of every other project." \
        "  Нужна --scope local (только папки окон): на уровне пользователя охрана мешала бы всем остальным проектам." ;;
  *)
    echo "  $TMUX_CMD --plugin-dir $PLUGIN"
    say "  This installer is from the folder $PLUGIN. Whether the plugin is also installed in Claude Code is unknown —" \
        "  Этот установщик — из папки $PLUGIN. Установлен ли плагин ещё и в Claude Code — не знаю,"
    say "  check: claude plugin list. If it is not there, start the window with --plugin-dir, otherwise the window has no guard." \
        "  проверьте: claude plugin list. Если там его нет — запускать окно с --plugin-dir, иначе окно без охраны."
    if [ -f "$REPO/.claude-plugin/marketplace.json" ]; then
      say "  To start without --plugin-dir — install the plugin into this folder only (optional):" \
          "  Чтобы запускать без --plugin-dir — поставить плагин только в эту папку (по желанию):"
      echo "    cd $WINDOW && claude plugin marketplace add $REPO --scope local"
      echo "    claude plugin install xursa-two-windows@xursa --scope local"
    fi ;;
esac
say "  (session name = the window folder's name; -A attaches to an existing session with the same name — the name must be unique)" \
    "  (имя сессии = имя папки окна; -A подключает к существующей сессии с тем же именем — имя должно быть уникальным)"
say "Guard check (not run by the installer): python3 $PLUGIN/hooks/tests/test_guard.py — expect PASS" \
    "Проверка охраны (не запускалась установщиком): python3 $PLUGIN/hooks/tests/test_guard.py — ждём PASS"
