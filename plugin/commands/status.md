---
description: Facts about this window's state — only what commands determined (plugin, config, role, git, marks)
---

Run the plugin's facts script and show the human its output as is:

`bash ${CLAUDE_PLUGIN_ROOT}/setup/status.sh`

The line above already holds the plugin's real path — run it as is. Only if it still shows the literal text
`${CLAUDE_PLUGIN_ROOT}` (not substituted): take the path from the hook message `[xursa-two-windows] … loaded from
the folder …` or `Installer: …/setup/install.sh` (ru: `… загружен из папки …`, `Установщик: …`); status.sh sits
next to install.sh. Do not search the disk for the plugin (`find`, `ls` over the home folder) — the hook will stop it.
The lines are printed in the language of [project] language (English when there is no translation).

Truth rule: about the window's state (whether the plugin is present, whether there is a config, whether the tree is
clean, whether there is a deploy mark) speak only by quoting this output. What the output lacks — "I don't know,
check: …".
