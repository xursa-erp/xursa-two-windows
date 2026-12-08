# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[SemVer](https://semver.org/).

## [0.2.1] — 2026-12-08

### Added
- `SECURITY.md`: what to report privately (GitHub private vulnerability reporting) and what is an ordinary bug.
- The plugin's README: the section "What the plugin runs, reads and writes" — every file it writes, what it reads
  (including the session transcript, for tool names only), which commands it runs; it uses no network. Three ways
  to use it; where to get support.
- README: the first screen says what this is (a Claude Code plugin), gives the two install lines and "Use it when".

### Fixed
- The plugin's README still said that the stand lock was not tested with a real docker. It was tried with a real
  docker once, on Linux (0.2.0); macOS is not tested.

## [0.2.0] — 2026-12-08

### Added
- README: the section "Why two windows" — how it is built (only what the hooks check), what is not here, the price.
- `ROADMAP.md`.
- A second example, `examples/fastapi-docker`: a small API, one compose service without published ports, checks
  that run inside the stand container, a check script with the stand lock.
- A demo of one cycle: `docs/demo.sh` (run it yourself; no Claude Code needed) and its recording `docs/demo.cast`.
  The hooks' answers in it are real; the windows' turns are narrated.

### Fixed
- `examples/todo/scripts/check.sh`: a refused second run with the same run name no longer wipes the raw file of
  the live run (the file was emptied before the lock was taken). Present in 0.1.0–0.1.2; if you copied this
  script into your project, move the line that empties the raw file below the `lock` call.

### Changed
- The stand lock was tried with a real docker (Linux, the `fastapi-docker` example): alive, a refused second run,
  none, doubt with a container left, dead after the stand was removed. The case "docker did not answer" is still
  covered only by a test with a substituted command; macOS is not tested. Details — `docs/stand-lock.md`.

## [0.1.2] — 2026-12-08

### Fixed
- `/xursa-two-windows:status`: a project repository without a first commit is shown as "[branch], no commits yet"
  instead of "don't know (fatal: …)".
- The commands `status` and `unlock` and the skills `setup` and `session` name the plugin's scripts by
  `${CLAUDE_PLUGIN_ROOT}`: a window no longer searches the disk for the plugin (the guard stopped that search).
  Checked live with `--plugin-dir`.

### Added
- `CONTRIBUTING.md`, issue templates (bug report, feature request) and a pull request template.
- README: badges (CI, license, Python 3.8+); the section "Windows — through WSL" — nothing has been checked on
  Windows or macOS, everything was run on Linux; git is named among the requirements.

### Changed
- README: installing from GitHub was run live once (version 0.1.1, local scope) — marketplace add, install,
  `/xursa-two-windows:start`, `/xursa-two-windows:status`, uninstall.
- `docs/stand-lock.md`: where to take the plugin's path for the unlock line.

## [0.1.1] — 2026-12-08

### Fixed
- GitHub Actions: the Python 3.8 job runs on `ubuntu-24.04` — `actions/setup-python` has no Python 3.8 build for
  the newest runner image, so in 0.1.0 that job failed before the checks started. The code has not changed.
- GitHub Actions: one run per push (branches and pull requests only; pushing a tag no longer starts a second run).

## [0.1.0] — 2026-12-08

The first public version.

### Added
- The Claude Code plugin `xursa-two-windows`: two window roles — the spec window (reviewer) and the Coder window;
  setup for a project is one file, `project.config`.
- First run: `/xursa-two-windows:start` — a step-by-step interview and installation of the window's files
  (`CLAUDE.md`, `project.config`, `HANDOFF.md`, `FINDINGS.md`, `decisions.md`, `task_plan.md`). The installer is
  `plugin/setup/install.sh`.
- The guard hook `guard.py` (PreToolUse): the window's boundaries by role, no deploy without the human's word,
  setup mode without `project.config`, everything stops on a broken config.
- `mark.py`: the deploy mark and the "yes" to installation — only on the human's words; the words are set in
  `[words]` in their language.
- The truth hook `truth.py` (Stop): a claim about state without a check does not reach the human; the answer form
  "Checked myself / Not checked".
- Labels on messages between the windows ([SPEC], [OK], [PLAN], [QUESTION], [RUN], [DIFF], [DONE], [BLOCKER];
  Russian set: [ТЗ], [ОК], [ПЛАН], [ВОПРОС], [СТЕНД], [ДИФФ], [ГОТОВО], [БЛОКЕР]): the hook does not send a message
  to the other window without a label in the first line. Rules for verifying what comes in ("verified by me /
  according to") and "do not agree without grounds".
- Branch mode of the Coder window (`[branches]`): a task branch `task/[topic]`, merge only `--ff-only` on the
  human's word (`[words] merge`), deploy only from the main branch with a clean tree; "ok" for a commit — with the
  hash. The installer turns the mode on for a project with git; in existing configs branch mode stays off until it
  is turned on explicitly.
- The stand lock (`hooks/lock.py`, the `[stand]` section): while a check run is going, the Coder window does not
  change the project and does not deploy; only the human releases a stuck lock. The `/unlock` command shows the state.
- Idle and timeouts: a notice when the other window goes idle instead of polling, the run limit
  `[stand] timeout_min`, the lines "start" and "RESULT" in the raw file of a check.
- Two languages. For the model — English: skills, commands. For the human — English and Russian: the windows'
  rules (`CLAUDE.md`), the starting files, the sample config, README and `docs/`. The messages of the hooks, the
  installer, `/status` and the sample check script are in the language of `[project] language`: the English text
  is in the code, the Russian translation is `hooks/messages_ru.py`; no translation for a language — English;
  before setup (no `project.config`) the language comes from the locale. Your own language — a
  `messages_[code].py` file next to it.
- Commands: `/spec`, `/review-diff`, `/deploy-check`, `/save-session`, `/start`, `/status`, `/unlock`.
- Skills: `write-spec`, `check-diff`, `session`, `setup`.
- Facts about a window's state: `setup/status.sh`.
- The sample project `examples/todo`, a description of a full cycle `docs/cycle-example.md`, the list of mistakes
  `docs/common-mistakes.md`.
- Tests of the hooks (`plugin/hooks/tests/test_guard.py`), a local run `tests/ci.sh`, GitHub Actions
  (Python 3.8 and 3.12).

### Known limitations
- The hooks protect against mistakes, not against a break-in: they do not replace the reviewer's check of the diff.
- The plugin is installed only into a window's folder (`--scope local`); at user level the hook without
  `project.config` stops work in every project.
- The hooks work in Claude Code; in the ordinary Claude chat they are not loaded.
- The stand lock is not tested on macOS (the branch without `/proc`, through `ps`) or with a real docker (the
  tests substitute the command).
