# Contributing

Thank you for looking into xursa-two-windows. This is a small template: two Claude Code windows, a human who
decides, and hooks that stop the common mistakes. Changes are welcome when they are small and about one thing.

## Before you open a pull request

Run every check with one command from the repository root:

```
bash tests/ci.sh
```

The last line must be `CI: PASS`. You need only bash, git and Python 3.8+ (standard library). No network, docker
or Claude Code is needed. GitHub Actions runs the same script on Python 3.8 and 3.12.

If you changed the plugin and Claude Code is installed, also run `claude plugin validate . --strict`.

## Rules

- **One topic — one pull request.** A fix, a feature and a rewording are three pull requests.
- **A change in a hook's behaviour comes with a check** in `plugin/hooks/tests/test_guard.py`: what is stopped and
  what is allowed.
- **Texts for the human come in pairs**: English and Russian (`README.md` and `README.ru.md`, `docs/` and
  `docs/ru/`, the windows' rules in `plugin/setup/windows/`). Hook messages: the English text is in the code, the
  Russian translation is in `plugin/hooks/messages_ru.py`. Skills and commands are English only.
- **No data and no secrets.** No real names, server addresses, domains, tokens, or anything copied from a real
  project. Examples are invented (`todo`, `example.com`).
- **Say only what you ran.** In the pull request write "checked" only about what you actually ran, and list what
  you did not check. The template asks this of its windows; it asks the same of us.

## Bugs and ideas

Open an issue and pick a template: a bug report or a feature request. A way around the guard hook is an ordinary
bug report too: the hooks protect against mistakes, not against a break-in. Remove paths, names and other
people's data from any output you paste. What to report privately instead — see [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your contribution is licensed under the [MIT License](LICENSE).
