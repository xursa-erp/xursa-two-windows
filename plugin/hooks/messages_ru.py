#!/usr/bin/env python3
"""messages_ru.py — Russian texts of the hooks: English text from the code → Russian text.

Used when [project] language = ru (messages.py). The {names} in braces are filled in by the code — keep them.
A text that is missing here is shown in English. The test "every hook text has a ru translation" keeps the two in step.
"""

MESSAGES = {
    # ---- guard.py: project.config ----
    "the window folder {window} has no project.config": "в папке окна {window} нет project.config",
    "If this folder is not meant for two windows, the plugin is loaded in the wrong place. "
    "Check: claude plugin list. Only if xursa-two-windows is enabled there at user level (user) — "
    "reinstall it into the right folders: claude plugin uninstall xursa-two-windows@xursa --scope user, "
    "then in the window folder: claude plugin install xursa-two-windows@xursa --scope local.":
        "Если эта папка не для двух окон — плагин загружен не туда. Проверить: claude plugin list. "
        "Только если там xursa-two-windows включён на уровне пользователя (user) — переустановить в нужные папки: "
        "claude plugin uninstall xursa-two-windows@xursa --scope user, затем в папке окна: "
        "claude plugin install xursa-two-windows@xursa --scope local.",
    "CLAUDE_PROJECT_DIR is not set — cannot find project.config.":
        "нет переменной CLAUDE_PROJECT_DIR — не знаю, где project.config.",
    "{path} is not a file. Only the human edits it.": "{path} — не файл. Его правит человек.",
    "project.config cannot be read: {err}": "project.config не читается: {err}",
    "project.config: unknown section [{sec}]. Known: {known}.":
        "project.config: неизвестный раздел [{sec}]. Известны: {known}.",
    "project.config: unknown key «{key}» in [{sec}]. Known: {known}.":
        "project.config: неизвестный ключ «{key}» в [{sec}]. Известны: {known}.",
    "project.config: [window] role = «{role}» — must be spec or coder.":
        "project.config: [window] role = «{role}» — нужно spec или coder.",
    "project.config: [project] root is not set — the project code folder.":
        "project.config: не задан [project] root — папка кода проекта.",
    "project.config: [deploy] push = «{push}» — must be allow, mark or never.":
        "project.config: [deploy] push = «{push}» — нужно allow, mark или never.",
    "project.config: [deploy] ttl_min — must be a number of minutes.":
        "project.config: [deploy] ttl_min — нужно число минут.",
    "project.config: [{sec}] {key}: bad regex «{rx}» ({err}).":
        "project.config: [{sec}] {key}: плохой regex «{rx}» ({err}).",
    "project.config: [branches] mode = «{mode}» — must be on or off.":
        "project.config: [branches] mode = «{mode}» — нужно on или off.",
    "project.config: [branches] main and prefix — no spaces and no «..»; main must not start with prefix.":
        "project.config: [branches] main и prefix — без пробелов и «..»; main не начинается с prefix.",
    "project.config: [stand] timeout_min — must be a number of minutes.":
        "project.config: [stand] timeout_min — нужно число минут.",
    "project.config: [stand] timeout_min — must be a number of minutes greater than zero.":
        "project.config: [stand] timeout_min — нужно число минут больше нуля.",
    "project.config: root = «{root}» — that is the whole lock folder, the boundary loses its meaning.":
        "project.config: root = «{root}» — это вся lock-папка, граница теряет смысл.",

    # ---- guard.py: paths ----
    "it is in the forbid list": "в списке forbid",
    "it is outside the window folder and the project": "вне папки окна и проекта",
    "project data and backups are changed only by the human (or by the cleanup script on their word)":
        "данные и бэкапы проекта меняет только человек (или скрипт уборки по его слову)",
    "there is no plan file list ({rel}) — first the plan and the human's «{ok}», then the list":
        "нет списка файлов плана ({rel}) — сначала план и «{ok}» человека, потом список",
    "the file is not in the plan list ({rel}) — extend the plan and get «{ok}»":
        "файла нет в списке плана ({rel}) — дополнить план и получить «{ok}»",
    "window settings, the hook and the deploy mark are changed only by the human":
        "настройки окна, хук и отметку деплоя меняет только человек",
    "the spec window only reads the project — edits are made by the Coder window":
        "окно ТЗ проект только читает — правки делает окно Кодера",
    "it is outside the window folder": "вне папки окна",
    "writing outside the window folder and temporary files": "запись вне папки окна и временных файлов",
    "{what}: write «{raw}» — {r}.": "{what}: запись «{raw}» — {r}.",
    "{what}: read «{raw}» — {r}.": "{what}: чтение «{raw}» — {r}.",
    "{what}: mention of «{name}» — a banned name (banned_names).":
        "{what}: упоминание «{name}» — запрещённое имя (banned_names).",
    "{what}: path «{path}» — {r}.": "{what}: путь «{path}» — {r}.",
    "{what}: the code writes to an unknown target, and the text mentions window settings or "
    "the hook. Give the write target as an explicit string (open('file', 'w')) so the hook "
    "can check it.":
        "{what}: код пишет неизвестно куда, а в тексте — настройки окна или хук. Цель записи — "
        "явной строкой (open('файл', 'w')), чтобы хук её проверил.",
    "{what}: code with a write next to the project — the spec window only reads the project.":
        "{what}: код с записью рядом с проектом — окно ТЗ проект только читает.",
    "{what}: a database write ({op}) — the spec window is read-only.":
        "{what}: запись в базу ({op}) — окну ТЗ только чтение.",
    "{what}: database access without PRAGMA query_only=ON — the spec window is read-only.":
        "{what}: работа с базой без PRAGMA query_only=ON — окну ТЗ только чтение.",

    # ---- guard.py: deploy ----
    "{what} — deploy and restart are not available to the spec window: the Coder window does "
    "that on the human's word.":
        "{what} — окну ТЗ деплой и перезапуск недоступны: это делает окно Кодера по слову человека.",
    "{what} — deploy only after the human's word: a separate message «{word}» in this session "
    "(the mark lives {min} min).":
        "{what} — деплой только после слова человека: отдельное сообщение «{word}» в этой сессии "
        "(отметка живёт {min} мин).",
    "{what} — {held}. Deploy after the run ends.": "{what} — {held}. Деплой — после конца прогона.",
    "{what} — right after a branch switch in the same command: deploy as a separate command.":
        "{what} — после переключения ветки в той же команде: деплой отдельной командой.",
    "{what} — deploy only from the main branch «{main}», now «{cur}». First merge the task "
    "branch (--ff-only, on the human's word).":
        "{what} — деплой только из основной ветки «{main}», сейчас «{cur}». "
        "Сначала слияние рабочей ветки (--ff-only, по слову человека).",
    "no branch": "нет ветки",
    "{what} — deploy only with a clean tree: there are uncommitted changes (git status).":
        "{what} — деплой только с чистым деревом: есть незакоммиченные правки (git status).",

    # ---- guard.py: branch mode ----
    "branch mode: git did not answer ({err}) — cannot check the branch, stop.":
        "режим веток: git не ответил ({err}) — не могу проверить ветку, стоп.",
    "branch mode: «{dir}» is not a git repository or HEAD cannot be read, stop.":
        "режим веток: «{dir}» — не репозиторий git или HEAD не читается, стоп.",
    "branch mode: git status did not answer — cannot check that the tree is clean, stop.":
        "режим веток: git status не ответил — не могу проверить чистоту дерева, стоп.",
    "git {opt} — replaces the repository; in branch mode only a plain git call.":
        "git {opt} — подмена репозитория; в режиме веток только обычный вызов git.",
    "git -c alias.… — a command under another name; forbidden in branch mode.":
        "git -c alias.… — команда под другим именем; в режиме веток запрещено.",
    "git {sub} after a branch switch in the same command — the hook sees the branch only before "
    "the run. Switch the branch in a separate command.":
        "git {sub} после переключения ветки в той же команде — хук видит ветку только до запуска. "
        "Переключение ветки — отдельной командой.",
    "git {sub} — rewrites or merges history past the check. Into the main branch — only "
    "git merge --ff-only {prefix}[topic] on the human's word.":
        "git {sub} — переписывает или сливает историю мимо проверки. В основную ветку — только "
        "git merge --ff-only {prefix}[тема] по слову человека.",
    "git {sub} — moving branches directly is forbidden.": "git {sub} — прямой сдвиг веток запрещён.",
    "git worktree — a second working copy bypasses the «one topic at a time» rule.":
        "git worktree — вторая рабочая копия обходит правило «одна тема за раз».",
    "git {sub} on the main branch «{main}» — commits get there only by merging a task branch.":
        "git {sub} на основной ветке «{main}» — коммиты в неё попадают только слиянием рабочей ветки.",
    "git commit --amend on the main branch «{main}» — rewrites an accepted commit.":
        "git commit --amend на основной ветке «{main}» — переписывает принятый коммит.",
    "branch mode: could not read the git index, stop.": "режим веток: не смог прочитать индекс git, стоп.",
    "git commit with -a / -i / -o / -p on the main branch «{main}» — the commit's contents "
    "are not visible in advance. First git add the files, then git commit as a separate "
    "command.":
        "git commit с -a / -i / -o / -p на основной ветке «{main}» — состав коммита не виден "
        "заранее. Сначала git add нужных файлов, потом git commit отдельной командой.",
    "git commit on the main branch «{main}»: the index is empty at check time. "
    "git add and git commit — as separate commands (the hook checks the commit's "
    "contents).":
        "git commit на основной ветке «{main}»: индекс пуст в момент проверки. "
        "git add и git commit — отдельными командами (хук сверяет состав коммита).",
    "git commit on the main branch «{main}» — work only in a task branch {prefix}[topic]. "
    "On the main branch only files from [coder] always may be committed; extra: {extra}.":
        "git commit на основной ветке «{main}» — работа только в рабочей ветке {prefix}[тема]. "
        "На основной можно коммитить только файлы из [coder] always; лишние: {extra}.",
    "git commit in branch «{cur}» — work only in a task branch {prefix}[topic].":
        "git commit в ветке «{cur}» — работа только в рабочей ветке {prefix}[тема].",
    "git reset to a commit on the main branch «{main}» — moves it past a merge.":
        "git reset на коммит при основной ветке «{main}» — сдвигает её мимо слияния.",
    "git merge — only «git merge --ff-only {prefix}[topic]», no other options.":
        "git merge — только «git merge --ff-only {prefix}[тема]», без других ключей.",
    "git merge — one task branch {prefix}[topic] is merged; «{given}» does not fit.":
        "git merge — сливается одна рабочая ветка {prefix}[тема]; «{given}» не подходит.",
    "git merge — only while on the main branch «{main}», now «{cur}».":
        "git merge — только находясь на основной ветке «{main}», сейчас «{cur}».",
    "git merge — merge only after the human's word: a separate message «{word}» in this "
    "session (the mark lives {min} min) or the deploy word.":
        "git merge — слияние только после слова человека: отдельное сообщение «{word}» в этой сессии "
        "(отметка живёт {min} мин) или слово деплоя.",
    "git push --all / --tags / --mirror — only the main or the current task branch is pushed.":
        "git push --all / --tags / --mirror — отправляется только основная или текущая рабочая ветка.",
    "git push «{ref}» — tags and custom refspecs are forbidden; only a branch name.":
        "git push «{ref}» — метки и свои refspec запрещены; только имя ветки.",
    "git push without a branch (HEAD is not on a branch) — only the main or a task branch "
    "is pushed.":
        "git push без ветки (HEAD не на ветке) — отправляется только основная или рабочая ветка.",
    "git push «{name}» — only the main branch «{main}» or the current task branch.":
        "git push «{name}» — можно только основную «{main}» или текущую рабочую ветку.",
    "git branch -D / -f / -M / -C — forced branch operations are for the human only.":
        "git branch -D / -f / -M / -C — принудительные действия с ветками только человек.",
    "git branch: the main branch «{main}» must not be deleted, renamed or copied.":
        "git branch: основную ветку «{main}» не удалять, не переименовывать и не копировать.",
    "git branch: a new branch name — only {prefix}[topic] (Latin letters, digits, . _ -).":
        "git branch: новое имя ветки — только {prefix}[тема] (латиница, цифры, . _ -).",
    "git {sub} -B / -C — forced re-creation of a branch is forbidden.":
        "git {sub} -B / -C — принудительное пересоздание ветки запрещено.",
    "git {sub} {opts} — only the human.": "git {sub} {opts} — только человек.",
    "git {sub} — switching branches with uncommitted changes is forbidden: first commit in "
    "the task branch (or the human's decision).":
        "git {sub} — переключение ветки при незакоммиченных правках запрещено: "
        "сначала коммит в рабочей ветке (или решение человека).",
    "new branch «{name}» — the name must be {prefix}[topic] (Latin letters, digits, . _ -, "
    "no «..»).":
        "новая ветка «{name}» — имя только {prefix}[тема] (латиница, цифры, . _ -, без «..»).",
    "branch mode: could not read the branch list, stop.": "режим веток: не смог прочитать список веток, стоп.",
    "there is already a task branch «{other}» — one topic at a time: first a merge or the human's "
    "decision.":
        "уже есть рабочая ветка «{other}» — одна тема за раз: сначала слияние или решение человека.",

    # ---- guard.py: git ----
    "git remote {sub} — the link to the remote repository is set up only by the human.":
        "git remote {sub} — связь с удалённым репозиторием настраивает только человек.",
    "git config --global/--system — changes settings outside the project, only the human.":
        "git config --global/--system — меняет настройки вне проекта, только человек.",
    "git push --force / +ref / branch deletion — never without the human.":
        "git push --force / +ref / удаление ветки — никогда без человека.",
    "git push — by project.config only the human publishes.": "git push — по project.config публикует только человек.",
    "git {sub} changes project files — {held}.": "git {sub} меняет файлы проекта — {held}.",
    "git {sub} — writes refs; the spec window compares origin with git ls-remote.":
        "git {sub} — пишет refs; окну ТЗ origin сверять через git ls-remote.",
    "git --output — writes a file; the spec window is read-only.": "git --output — запись в файл; окну ТЗ только чтение.",
    "git {sub} in the project — the spec window only reads git (log, show, diff, status, "
    "ls-remote …).":
        "git {sub} в проекте — окно ТЗ git только читает (log, show, diff, status, ls-remote …).",
    "git {sub} {opts} — rollback and loss of changes only on the human's word.":
        "git {sub} {opts} — откат и потеря правок только словом человека.",
    "git commit --no-verify — do not skip pre-commit checks.":
        "git commit --no-verify — проверки перед коммитом не пропускать.",
    "git apply from a pipe — the paths are not visible; give the patch as a file so the hook "
    "can check it against the plan.":
        "git apply из трубы — пути не видны; патч файлом, чтобы хук сверил его с планом.",
    "patch «{file}» cannot be read — not letting it through blind.": "патч «{file}» не читается — не пускаю вслепую.",

    # ---- guard.py: docker ----
    "{what} — containers are brought up and changed only by the human or a project script "
    "(a stand — by its own script).":
        "{what} — контейнеры поднимает и меняет только человек или скрипт проекта (стенд — своим скриптом).",
    "docker stats without --no-stream — it will not finish; add --no-stream.":
        "docker stats без --no-stream — не завершится; добавить --no-stream.",
    "docker build with the production tag — the next up will take an unchecked image; "
    "use a stand tag or no -t.":
        "docker build с тегом прода — следующий up возьмёт непроверенный образ; тег стенда или без -t.",
    "{what} — removing and starting containers, images, volumes — only the human or a project script.":
        "{what} — удаление и запуск контейнеров, образов, томов — только человек или скрипт проекта.",
    "{what} with a heredoc — it is not visible what will run; give the script as a file through "
    "«< file».":
        "{what} с heredoc — не видно, что выполнится; скрипт файлом через «< файл».",
    "{what}: a write command inside — the spec window is read-only.":
        "{what}: внутри команда записи — окну ТЗ только чтение.",
    "{what}: file «{file}» cannot be read — not letting it through blind.":
        "{what}: файл «{file}» не читается — не пускаю вслепую.",

    # ---- guard.py: commands ----
    "redirect >": "перенаправление >",
    "redirect <": "перенаправление <",
    "the xursa-two-windows installer — only at first setup (/xursa-two-windows:start) or by "
    "the human; the window is already set up.":
        "установщик xursa-two-windows — только при первой настройке (/xursa-two-windows:start) или человеком "
        "сам; окно уже настроено.",
    "xargs {cmd} — the hook cannot see the paths; list the files explicitly.":
        "xargs {cmd} — пути не видны хуку; перечислить файлы явно.",
    "{cmd} over «{path}» would walk into forbidden folders — search in the window folder "
    "or the project.":
        "{cmd} по «{path}» обойдёт запрещённые папки — искать в папке окна или проекта.",
    "rsync to another server — only the human.": "rsync на другой сервер — только человек.",
    "patch from a pipe — the paths are not visible; give the patch as a file (-i file).":
        "patch из трубы — пути не видны; патч файлом (-i файл).",
    "find with a write": "find с записью",
    "cd «{dir}» — {r}.": "cd «{dir}» — {r}.",
    "it is above the window folder and the project": "выше папки окна и проекта",
    "{cmd} — outside connections and GitHub are for the human only.":
        "{cmd} — внешние подключения и GitHub только у человека.",
    "{cmd} with data upload — the spec window may only GET.": "{cmd} с отправкой данных — окну ТЗ только GET.",
    "wget without -O -": "wget без -O -",
    "{var}=… git — the variable replaces the repository or git's behaviour; only a plain "
    "git call.":
        "{var}=… git — переменная подменяет репозиторий или поведение git; только обычный вызов git.",
    "kubectl — only the human may change the cluster (the window may: get, describe, logs).":
        "kubectl — менять кластер может только человек (окну: get, describe, logs).",
    "{cmd} {arg} — the system and deploy are for the human only.": "{cmd} {arg} — система и деплой только у человека.",
    "crontab — only the human may change the schedule (the window may: crontab -l).":
        "crontab — менять расписание может только человек (окну: crontab -l).",
    "{cmd} directly on the database — the spec window may only use code with "
    "PRAGMA query_only=ON.":
        "{cmd} напрямую к базе — окну ТЗ только код с PRAGMA query_only=ON.",
    "py_compile/compileall — writes __pycache__ next to the code; check syntax with ast.parse "
    "or node --check.":
        "py_compile/compileall — пишет __pycache__ рядом с кодом; синтаксис — ast.parse или node --check.",
    "python -m {mod} — writes into the project; the Coder window runs the tests, the spec window "
    "gets its raw output.":
        "python -m {mod} — пишет в проект; тесты гоняет окно Кодера, окну ТЗ — его сырой вывод.",
    "{cmd} < «{file}» — the file cannot be read, not letting it through blind.":
        "{cmd} < «{file}» — файл не читается, не пускаю вслепую.",
    "{cmd} {script} — the file cannot be read, not letting it through blind.":
        "{cmd} {script} — файл не читается, не пускаю вслепую.",
    "bash -c is nested too deep — not letting it through blind.":
        "слишком глубокая вложенность bash -c — не пускаю вслепую.",
    "lock.py lock / release / unlock — the stand lock is set and released only by the run script "
    "([stand] scripts), by hand — only the human. The window may: lock.py state.":
        "lock.py lock / release / unlock — замок стенда ставит и снимает только скрипт прогона "
        "([stand] scripts), вручную — только человек. Окну можно: lock.py state.",
    "«{match}» — forbidden in project.config ([guard] deny).": "«{match}» — запрещено в project.config ([guard] deny).",
    "«{cmd}» (deploy from project.config)": "«{cmd}» (деплой из project.config)",
    "«{match}» (deploy by [deploy] match)": "«{match}» (деплой по [deploy] match)",
    "publishing a package — only the human.": "публикация пакета — только человек.",
    "«{match}» — the spec window does not need to install packages.":
        "«{match}» — установка пакетов окну ТЗ не нужна.",
    "command": "команда",

    # ---- guard.py: messages to the other window ----
    "the message to the other window is empty — it needs text, and the first line starts with "
    "a label.":
        "сообщение второму окну пустое — нужен текст, первая строка начинается с метки.",
    "the message to the other window has no label in the first line. Labels: {labels} — "
    "one label at the very start, then the point in one line.":
        "сообщение второму окну без метки в первой строке. Метки: {labels} — "
        "одна метка в самом начале, затем суть одной строкой.",

    # ---- guard.py: setup mode ----
    "xursa-two-windows is not set up in this folder yet ({window}: no project.config). "
    "Type /xursa-two-windows:start — it walks you through the steps. Until it is set up, the guard stops "
    "every action of the window. {hint}":
        "xursa-two-windows ещё не настроен в этой папке ({window}: нет project.config). "
        "Наберите /xursa-two-windows:start — проведу по шагам. "
        "Пока настройки нет, охрана останавливает все действия окна. {hint}",
    "setup mode: the installer — as one command, without ; & | ` $ ( ) < > and line breaks.":
        "режим настройки: установщик — одной командой, без ; & | ` $ ( ) < > и переносов строк.",
    "setup mode: every installer option must have a value.":
        "режим настройки: у каждого ключа установщика должно быть значение.",
    "setup mode: option «{key}» is not allowed. Allowed: {keys}.":
        "режим настройки: ключ «{key}» не разрешён. Можно: {keys}.",
    "setup mode: option «{key}» is given twice.": "режим настройки: ключ «{key}» дважды.",
    "setup mode: the Coder window is installed only into this folder — --project {window}.":
        "режим настройки: окно Кодера ставится только в эту папку — --project {window}.",
    "setup mode: the spec window is installed only into this folder — --window {window}.":
        "режим настройки: окно ТЗ ставится только в эту папку — --window {window}.",
    "setup mode: --project — an existing project folder next to the spec window "
    "(not inside it and not above it).":
        "режим настройки: --project — существующая папка проекта рядом с окном ТЗ (не внутри него и не над ним).",
    "setup mode: --role spec or --role coder.": "режим настройки: --role spec или --role coder.",
    "setup mode: installation — only after the human's «yes» as a separate message in this window "
    "(lives {min} min). Or the human runs the same line themselves through «!».":
        "режим настройки: установка — только после «да» человека отдельным сообщением в этом окне "
        "(живёт {min} мин). Или человек запускает эту же строку сам через «!».",
    "setup": "настройка",

    # ---- guard.py: the stop line ----
    "the window is running in «{cwd}» — {r}. Start the window from its own folder.":
        "окно работает в «{cwd}» — {r}. Запускать окно из его папки.",
    "guard ({role} window): stopped — {msg}": "guard (окно {role}): остановлено — {msg}",
    "guard: parse error, stopped ({err}). Rewrite the command more simply.":
        "guard: ошибка разбора, остановлено ({err}). Переписать команду проще.",

    # ---- words.py ----
    "[words] {key} = «{raw}» — not a single word": "[words] {key} = «{raw}» — нет ни одного слова",
    "[words] {key} is empty, and there is no default set for language «{lang}» — "
    "set all [words] ({keys})":
        "[words] {key} пуст, а набора по умолчанию для языка «{lang}» нет — задайте все слова [words] ({keys})",

    # ---- lock.py ----
    "ps did not answer ({err})": "ps не ответил ({err})",
    "/proc/{pid} cannot be read ({err})": "/proc/{pid} не читается ({err})",
    "ps did not show the process command": "ps не показал команду процесса",
    "the lock file cannot be read ({err})": "метка не читается ({err})",
    "the lock file is broken (pid, name or start)": "метка битая (pid, name или start)",
    "docker did not answer ({err})": "docker не ответил ({err})",
    "docker did not answer (non-zero code)": "docker не ответил (код не 0)",
    "the run process is not alive, but stand containers remain":
        "процесс прогона не жив, но контейнеры стенда остались",
    "the run process is not alive": "процесс прогона не жив",
    "the PID is taken by another process (a different start time)":
        "PID занят другим процессом (время старта другое)",
    "stand lock released: run {name} (PID {pid}) — {reason}": "замок стенда снят: прогон {name} (PID {pid}) — {reason}",
    "the lock file cannot be read": "метка не читается",
    "{name} (PID {pid}, since {date})": "{name} (PID {pid}, с {date})",
    "the start time cannot be read, limit {limit} min": "время начала не читается, предел {limit} мин",
    "running {spent} min, limit {limit} min — LIMIT EXCEEDED: the run seems to be hung":
        "идёт {spent} мин, предел {limit} мин — ПРЕДЕЛ ПРЕВЫШЕН: прогон, похоже, завис",
    "running {spent} min, limit {limit} min": "идёт {spent} мин, предел {limit} мин",
    "run {run} is in progress — writing to the project is forbidden until it ends":
        "идёт прогон {run} — до его конца запись в проект запрещена",
    "[BLOCKER] the stand lock is in doubt: {reason}; run {run}. Writing to the project is forbidden "
    "until the human releases the lock: {line}":
        "[БЛОКЕР] замок стенда под сомнением: {reason}; прогон {run}. Запись в проект запрещена, "
        "пока человек не снимет замок: {line}",
    "process {pid} does not exist": "процесса {pid} нет",
    "process {pid} is not the one that called lock.py (the lock is set and released by the run "
    "script itself)":
        "процесс {pid} — не тот, кто вызвал lock.py (замок ставит и снимает сам скрипт прогона)",
    "cannot check process {pid}: {err}": "не могу проверить процесс {pid}: {err}",
    "process {pid} is not a run script from [stand] scripts ({scripts})":
        "процесс {pid} — не скрипт прогона из [stand] scripts ({scripts})",
    "the list is empty": "список пуст",
    "lock.py: lock [name] [PID] | release [PID] | state | unlock | limit":
        "lock.py: lock [имя] [PID] | release [PID] | state | unlock | limit",
    "lock.py: project.config not found (run it from the window folder)":
        "lock.py: не нашёл project.config (запускать из папки окна)",
    "none — no lock file, writing to the project is not limited by the lock":
        "none — метки нет, запись в проект не ограничена замком",
    "alive — run {run} is in progress; {time}": "alive — идёт прогон {run}; {time}",
    "dead — {reason}; the hook will remove the lock file at the next write (run {run})":
        "dead — {reason}; метку снимет хук при следующей записи (прогон {run})",
    "doubt — {reason}; run {run}. To release: {line}": "doubt — {reason}; прогон {run}. Снять: {line}",
    "stand lock: {text}\nlock file: {path}": "замок стенда: {text}\nфайл метки: {path}",
    "stand lock: no lock file — nothing to release": "замок стенда: метки нет — снимать нечего",
    "stand lock: run {run} is in progress — not releasing a live run. Wait for it to end or stop "
    "the run itself.":
        "замок стенда: идёт прогон {run} — живой прогон не снимаю. Дождаться конца или остановить сам прогон.",
    "stand lock: {reason} — not releasing. First remove the cause (stop the stand containers, "
    "check docker), then repeat.":
        "замок стенда: {reason} — не снимаю. Сначала убрать причину (остановить контейнеры стенда, "
        "проверить docker), потом повторить.",
    "the lock file is broken": "метка битая",
    "stand lock released by the human (unlock): {reason}": "замок стенда снят человеком (unlock): {reason}",
    "stand lock released: {reason}": "замок стенда снят: {reason}",
    "lock.py: the PID of the run script is needed (in bash — $$)": "lock.py: нужен PID скрипта прогона (в bash — $$)",
    "lock.py {mode}: refused — {why}": "lock.py {mode}: отказ — {why}",
    "lock.py release: refused — the lock file does not belong to this process ({whose})":
        "lock.py release: отказ — метка не этого процесса ({whose})",
    "no lock file": "метки нет",
    "lock.py lock: the run name — lowercase Latin letters, digits and «-»":
        "lock.py lock: имя прогона — строчные латинские буквы, цифры и «-»",
    "lock.py lock: refused — the lock is taken: {reason} ({run})": "lock.py lock: отказ — замок занят: {reason} ({run})",
    "a run is in progress": "идёт прогон",
    "lock.py lock: refused — the lock has just been taken by another run":
        "lock.py lock: отказ — замок только что занял другой прогон",

    # ---- mark.py ----
    "[xursa-two-windows] This plugin instance is loaded from Claude Code's plugin cache (installed "
    "through a marketplace). Which folders it is enabled for is unknown — check: claude plugin list.\n"
    "[xursa-two-windows] To restart the window: {tmux}":
        "[xursa-two-windows] Этот экземпляр плагина загружен из кэша плагинов Claude Code (установлен через "
        "marketplace). Для каких папок он включён — не знаю, проверьте: claude plugin list.\n"
        "[xursa-two-windows] Перезапуск окна: {tmux}",
    "[xursa-two-windows] This plugin instance is loaded from the folder {root} (--plugin-dir). Whether the "
    "plugin is also installed for this folder or for all folders is unknown — check: claude plugin list. "
    "If it is not there, restart the window only with --plugin-dir, otherwise the window runs without "
    "the guard: {tmux} --plugin-dir {root}":
        "[xursa-two-windows] Этот экземпляр плагина загружен из папки {root} (--plugin-dir). Установлен ли плагин "
        "ещё и в эту папку или для всех папок — не знаю, проверьте: claude plugin list. Если там его нет — "
        "перезапускать окно только с --plugin-dir, иначе окно будет без охраны: {tmux} --plugin-dir {root}",
    "[xursa-two-windows] It looks like you are just starting: xursa-two-windows is not set up in this "
    "folder ({window}) yet. Type /xursa-two-windows:start — it walks you through the steps. Until it is "
    "set up, the guard stops every action of the window — that is by design. {hint}\n"
    "[xursa-two-windows] Installer (for /xursa-two-windows:start): {installer}  Window folder: {window}\n":
        "[xursa-two-windows] Похоже, вы только начинаете: в этой папке ({window}) xursa-two-windows ещё не "
        "настроен. Наберите /xursa-two-windows:start — проведу по шагам. Пока настройки нет, охрана останавливает "
        "все действия окна — так задумано. {hint}\n"
        "[xursa-two-windows] Установщик (для /xursa-two-windows:start): {installer}  Папка окна: {window}\n",
    "[xursa-two-windows] «Yes» to the installation accepted (10 minutes, this session): the installer "
    "may be run with the line from the summary.\n"
    "[xursa-two-windows] Installer: {installer}  Window folder: {window}":
        "[xursa-two-windows] «Да» на установку принято (10 минут, эта сессия): можно запустить установщик "
        "строкой из итога.\n"
        "[xursa-two-windows] Установщик: {installer}  Папка окна: {window}",
    "[xursa-two-windows] project.config: {err} Until it is fixed, the guard hook stops every action.":
        "[xursa-two-windows] project.config: {err} Пока не исправлено, хук-охранник останавливает все действия.",
    "[xursa-two-windows] Session start: first restore the state from HANDOFF or the plan (skill "
    "session), time — by the date command. No work before that. Answer in the language: {lang}.\n":
        "[xursa-two-windows] Начало сессии: сначала восстановить состояние по HANDOFF или плану (скилл session), "
        "время — командой date. До этого — никакой работы. Отвечать на языке: {lang}.\n",
    "[xursa-two-windows] Deploy mark set for {min} min (this session). "
    "Order: tests FAIL=0 → backup → deploy → check → push last.":
        "[xursa-two-windows] Отметка деплоя поставлена на {min} мин (эта сессия). "
        "Порядок: тесты FAIL=0 → бэкап → деплой → проверка → push последним.",
    "[xursa-two-windows] Merge mark set for {min} min (this session): git merge --ff-only "
    "{prefix}[topic] while on branch {main}. Deploy — by a separate word.":
        "[xursa-two-windows] Отметка слияния поставлена на {min} мин (эта сессия): "
        "git merge --ff-only {prefix}[тема], находясь на ветке {main}. Деплой — отдельным словом.",
    "[xursa-two-windows] The merge word came from another window's message, it does not count: "
    "merge only on the human's word in this window. The mark is NOT set.":
        "[xursa-two-windows] Слово слияния — из сообщения другого окна, оно не считается: "
        "слияние только по слову человека в этом окне. Отметка НЕ поставлена.",
    "[xursa-two-windows] The deploy word came from another window's message, it does not count: "
    "deploy only from the human in this window. The mark is NOT set.":
        "[xursa-two-windows] Слово деплоя — из сообщения другого окна, оно не считается: "
        "деплой только от человека в этом окне. Отметка НЕ поставлена.",
    "[xursa-two-windows] The deploy word is not a separate message — the mark is NOT set. "
    "Do not start the deploy; ask the human again: a separate one-word message is needed.":
        "[xursa-two-windows] Слово деплоя не отдельной командой — отметка НЕ поставлена. "
        "Деплой не начинать; переспросить человека: нужно отдельное сообщение из одного слова.",
    "[xursa-two-windows] Session: follow the skill session (command /xursa-two-windows:save-session); "
    "state — by commands, not from memory.":
        "[xursa-two-windows] Сессия: делать по скиллу session (команда /xursa-two-windows:save-session), "
        "состояние — командами, не по памяти.",
    "[xursa-two-windows] mark.py: error ({err}); marks are NOT set.":
        "[xursa-two-windows] mark.py: ошибка ({err}); отметки НЕ поставлены.",

    # ---- truth.py ----
    "transcript not read ({err}); the claim «{word}» was not checked by the hook":
        "transcript не прочитан ({err}); утверждение «{word}» не проверено хуком",
    "The reply states «{word}» («{sentence}»), but nothing was checked in this turn (no Bash, Read or "
    "Grep). Check it with a command — or say you did not check / whose words these are.":
        "В ответе есть утверждение «{word}» («{sentence}»), но в этом ходе ничего не проверено "
        "(ни Bash, ни Read, ни Grep). Проверь командой — или напиши, что не проверял / со слов кого.",
    "xursa-two-windows: claim not verified (not holding a second time). ":
        "xursa-two-windows: утверждение не проверено (второй раз не держу). ",
    "xursa-two-windows (truth rule): ": "xursa-two-windows (правило правды): ",
    "truth.py: error ({err})": "truth.py: ошибка ({err})",

    # ---- setup/status.py ----
    "file {path}": "файл {path}",
    "present, {min} min left, session {session}": "есть, осталось {min} мин, сессия {session}",
    "present, but expired": "есть, но истекла",
    "none": "нет",
    "cannot be read ({err})": "не читается ({err})",
    "window folder": "папка окна",
    "CLAUDE_PROJECT_DIR or the current folder": "CLAUDE_PROJECT_DIR или текущая папка",
    "Claude Code's plugin cache (installed through a marketplace)":
        "кэш плагинов Claude Code (установлен через marketplace)",
    "a folder (--plugin-dir or a manual run)": "папка (--plugin-dir или запуск вручную)",
    "this plugin instance": "этот экземпляр плагина",
    "this script's path": "путь этого скрипта",
    "could not run ({err})": "не удалось запустить ({err})",
    "xursa-two-windows is not in the list": "xursa-two-windows в списке нет",
    "command in the window folder, code {rc}": "команда в папке окна, код {rc}",
    "none — setup mode (/xursa-two-windows:start)": "нет — режим настройки (/xursa-two-windows:start)",
    "broken: {err}": "сломан: {err}",
    "parsed by guard.load_config": "разбор guard.load_config",
    "present, readable": "есть, читается",
    "role": "роль",
    "project (root)": "проект (root)",
    "other window (peer)": "второе окно (peer)",
    "not set": "не задано",
    "answer language": "язык ответов",
    "words": "слова",
    "[words] + the language's set": "[words] + набор языка",
    " … {n} more": " … ещё {n}",
    "project git": "git проекта",
    "the tree is clean": "дерево чистое",
    "changed and new files: {n} — {names}": "изменённых и новых файлов: {n} — {names}",
    "don't know ({why})": "не знаю ({why})",
    "no commits yet": "коммитов ещё нет",
    "stand lock": "замок стенда",
    "none — no lock file": "none — метки нет",
    "dead — {reason} (the hook will remove the lock file at the next write)":
        "dead — {reason} (метку снимет хук при следующей записи)",
    "doubt — {reason}; the human can release it: {line}": "doubt — {reason}; снять может человек: {line}",
    "file {path}, process by PID": "файл {path}, процесс по PID",
    "run scripts": "скрипты прогона",
    "none set": "не заданы",
    "[stand] scripts or [commands] stand": "[stand] scripts или [commands] stand",
    "branch mode": "режим веток",
    "on: main «{main}», task branches «{prefix}[topic]»": "on: основная «{main}», рабочие «{prefix}[тема]»",
    "task branches": "рабочие ветки",
    "don't know": "не знаю",
    "merge mark": "отметка слияния",
    "deploy mark": "отметка деплоя",
    "plan file list": "список файлов плана",
    "present, lines: {n}": "есть, строк: {n}",
}
